"""Main ADK Agent implementation."""

import asyncio
import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional, Union

from google import genai
from google.genai import types

from ..config import settings
from ..models import AgentMessage
from ..models.session import AgentSessionState
from ..utils import A2UIBuilder
from .tool_discovery import ToolDiscoveryService, ToolAdapter

logger = logging.getLogger(__name__)


class ADKAgent:
    """Root agent implementation using Google Gemini API.
    
    Integrates with Gemini model via Vertex AI for intelligent assistance.
    Discovers tools dynamically from both MCP servers and A2A agents.
    """
    
    def __init__(self, tool_discovery: ToolDiscoveryService):
        """Initialize the ADK agent.
        
        Args:
            tool_discovery: Tool discovery service instance
        """
        self.tool_discovery = tool_discovery
        self._client: Optional[genai.Client] = None
        self._initialized = False
        
        # Register as listener for tool discovery events
        tool_discovery.add_listener(self._on_tools_discovered)
        
        logger.info("*** ADKAgent initialized - waiting for tool discovery...")
    
    async def initialize(self) -> None:
        """Initialize the Gemini client."""
        if self._initialized:
            return
        
        try:
            # Initialize Gemini client with Vertex AI
            self._client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location
            )
            self._initialized = True
            logger.info(
                f"*** Gemini client initialized with model: {settings.gemini_model}"
            )
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    def _on_tools_discovered(self, source: str, tools: List[ToolAdapter]) -> None:
        """Callback when tools are discovered."""
        logger.info(f"*** Tools discovered from {source}: {len(tools)} tools")
    
    def _build_system_instruction(self) -> str:
        """Build the system instruction based on available tools."""
        tools = self.tool_discovery.get_all_tools()
        tool_descriptions = []
        
        for tool in tools:
            tool_descriptions.append(f"- {tool.name}: {tool.description}")
        
        instruction = f"""You are {settings.agent_name}, {settings.agent_description}

⚠️ CRITICAL RULES - MUST FOLLOW ⚠️:
1. When users ask you to perform tasks, use the available tools
2. NEVER respond with text before calling the appropriate tool
3. NEVER invent or make up data - ALWAYS use tools when available
4. DO NOT return JSON manually - the tools return properly formatted data

⛔ FORBIDDEN OUTPUT PATTERNS - NEVER DO THESE:
- NEVER output tool calls as text like "toolName(param='value')"
- NEVER wrap tool calls in code blocks
- NEVER write function call syntax in your response
- If you want to call a tool, USE THE FUNCTION CALLING MECHANISM, not text output

Available Tools:
{chr(10).join(tool_descriptions) if tool_descriptions else "No tools currently available."}

📋 RESPONSE FORMATTING:
When presenting tool results to the user, include ALL important details.
Format the response nicely with clear labels for each piece of information.

🎨 A2UI FORMAT - FOR RICH UI RESPONSES:
When tools return structured data, format the response as a JSON object:
{{"format":"a2ui","components":[...array of components...]}}

Component types:
- {{"type":"heading","content":"Title"}} - for headings
- {{"type":"text","content":"Body text","variant":"body"}} - for text
- {{"type":"card","title":"Card Title","subtitle":"Subtitle","content":"Card content"}} - for cards
- {{"type":"list","items":["item1","item2"],"ordered":false}} - for lists
- {{"type":"status","message":"Success!","status":"success"}} - for status messages
- {{"type":"divider"}} - for visual separators

IMPORTANT: Output ONLY the JSON object when using A2UI format, no text before or after.

REMEMBER: Use function calling to invoke tools. Never output tool syntax as text!
"""
        return instruction
    
    def _build_tools_config(self) -> Optional[List[types.Tool]]:
        """Build the tools configuration for Gemini."""
        tools = self.tool_discovery.get_all_tools()
        
        if not tools:
            return None
        
        function_declarations = []
        for tool in tools:
            func_decl = tool.get_function_declaration()
            function_declarations.append(
                types.FunctionDeclaration(
                    name=func_decl["name"],
                    description=func_decl["description"],
                    parameters=func_decl.get("parameters")
                )
            )
        
        return [types.Tool(function_declarations=function_declarations)]
    
    async def process_message(
        self,
        session_state: AgentSessionState,
        user_message: str,
        message_callback: Callable[[str], None]
    ) -> None:
        """Process a user message and generate a response.
        
        Args:
            session_state: Current session state
            user_message: User's message
            message_callback: Callback to send response messages
        """
        try:
            logger.info(f"\n{'='*60}")
            logger.info(f"🤖 [AGENT] Processing user message")
            logger.info(f"   ├─ Session ID: {session_state.session_id}")
            logger.info(f"   ├─ User ID: {session_state.user_id}")
            logger.info(f"   └─ Message: {user_message[:100]}{'...' if len(user_message) > 100 else ''}")
            logger.info(f"{'='*60}")
            
            # Ensure client is initialized
            await self.initialize()
            
            # Check if tools are available
            if not self.tool_discovery.are_any_tools_available():
                error_message = self.tool_discovery.get_user_friendly_error(user_message)
                logger.warning("*** No tools available. Returning friendly error.")
                a2ui_response = A2UIBuilder.wrap_text(error_message)
                message_callback(json.dumps(a2ui_response))
                return
            
            # Detect special requests
            wants_json = self._detect_json_request(user_message)
            wants_read_aloud = self._detect_read_aloud_request(user_message)
            
            if wants_read_aloud:
                user_message = self._strip_read_aloud_command(user_message)
            
            logger.info(f"*** User wants JSON: {wants_json}, read aloud: {wants_read_aloud}")
            
            # Build conversation history for context
            contents = self._build_conversation_contents(session_state, user_message)
            
            # Generate response with tool calling
            response = await self._generate_response(contents, wants_json)
            
            # Format and send response
            formatted_response = self._format_response(response, wants_json, wants_read_aloud)
            message_callback(formatted_response)
            
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            error_response = A2UIBuilder.wrap_text(
                f"I apologize, but I encountered an error: {str(e)}"
            )
            message_callback(json.dumps(error_response))
    
    def _build_conversation_contents(
        self,
        session_state: AgentSessionState,
        current_message: str
    ) -> List[types.Content]:
        """Build conversation contents including history."""
        contents = []
        
        # Add recent conversation history (last 10 messages)
        for msg in session_state.conversation_history[-10:]:
            role = "user" if msg.type == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)]
                )
            )
        
        # Add current user message
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=current_message)]
            )
        )
        
        return contents
    
    async def _generate_response(
        self,
        contents: List[types.Content],
        wants_json: bool = False
    ) -> types.GenerateContentResponse:
        """Generate response using Gemini with tool calling."""
        
        system_instruction = self._build_system_instruction()
        tools_config = self._build_tools_config()
        
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=settings.gemini_temperature,
            max_output_tokens=settings.gemini_max_tokens,
            tools=tools_config,
        )
        
        logger.info(f"🧠 [LLM] Calling Gemini model: {settings.gemini_model}")
        logger.info(f"   └─ Contents count: {len(contents)}, Tools available: {tools_config is not None}")
        
        response = await asyncio.to_thread(
            self._client.models.generate_content,
            model=settings.gemini_model,
            contents=contents,
            config=config
        )
        
        logger.info(f"✅ [LLM] Gemini response received")
        
        # Check if response contains function calls
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.function_call:
                    # Execute the function call
                    response = await self._handle_function_call(
                        contents, config, response, wants_json
                    )
                    break
        
        return response
    
    async def _handle_function_call(
        self,
        contents: List[types.Content],
        config: types.GenerateContentConfig,
        initial_response: types.GenerateContentResponse,
        wants_json: bool = False
    ) -> types.GenerateContentResponse:
        """Handle function calls in the response."""
        
        # Extract function call
        function_call = None
        for part in initial_response.candidates[0].content.parts:
            if part.function_call:
                function_call = part.function_call
                break
        
        if not function_call:
            return initial_response
        
        tool_name = function_call.name
        tool_args = dict(function_call.args) if function_call.args else {}
        
        logger.info(f"\n{'─'*40}")
        logger.info(f"🔧 [TOOL CALL] Function call detected")
        logger.info(f"   ├─ Tool name: {tool_name}")
        logger.info(f"   └─ Arguments: {json.dumps(tool_args, indent=2)}")
        logger.info(f"{'─'*40}")
        
        # Find and execute the tool
        tool = self.tool_discovery.get_tool_by_name(tool_name)
        if not tool:
            logger.error(f"❌ [TOOL] Tool not found: {tool_name}")
            return initial_response
        
        # Execute the tool
        logger.info(f"⏳ [TOOL] Executing tool: {tool_name}...")
        result = await tool.execute(tool_args)
        
        result_str = json.dumps(result) if isinstance(result, (dict, list)) else str(result)
        truncated_result = result_str[:300] + "..." if len(result_str) > 300 else result_str
        logger.info(f"✅ [TOOL] Tool {tool_name} completed")
        logger.debug(f"   └─ Result: {truncated_result}")
        
        # If user wants JSON, return formatted result directly
        if wants_json:
            a2ui_response = (
                A2UIBuilder.create()
                .add_heading(f"📊 {self._format_tool_title(tool_name)}")
                .add_json_tree("Results", result, "tree", False)
                .build()
            )
            # Store in response for later formatting
            initial_response._tool_result = json.dumps(a2ui_response)
            initial_response._tool_name = tool_name
            return initial_response
        
        # Build function response and get LLM to format it
        function_response = types.Part.from_function_response(
            name=tool_name,
            response=result
        )
        
        # Add the assistant's function call and the function response to contents
        updated_contents = list(contents)
        updated_contents.append(initial_response.candidates[0].content)
        updated_contents.append(
            types.Content(
                role="user",
                parts=[function_response]
            )
        )
        
        # Get LLM to format the response
        final_response = await asyncio.to_thread(
            self._client.models.generate_content,
            model=settings.gemini_model,
            contents=updated_contents,
            config=config
        )
        
        # Store tool result for fallback formatting
        final_response._tool_result = result
        final_response._tool_name = tool_name
        
        return final_response
    
    def _format_response(
        self,
        response: types.GenerateContentResponse,
        wants_json: bool = False,
        wants_read_aloud: bool = False
    ) -> str:
        """Format the Gemini response for the frontend."""
        
        # Check if we have a direct A2UI response from JSON request
        if hasattr(response, '_tool_result') and wants_json:
            if isinstance(response._tool_result, str):
                return response._tool_result
        
        # Extract text from response
        response_text = ""
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.text:
                    response_text += part.text
        
        # Check if response is already A2UI formatted
        if response_text.strip():
            try:
                # Try to parse as JSON
                json_content = response_text
                if response_text.strip().startswith("```"):
                    # Extract from code block
                    json_content = re.sub(r'^```(?:json)?\s*', '', response_text.strip())
                    json_content = re.sub(r'```\s*$', '', json_content)
                
                parsed = json.loads(json_content)
                
                # Check if it's A2UI format
                if isinstance(parsed, dict):
                    if parsed.get("format") == "a2ui" and "components" in parsed:
                        if wants_read_aloud:
                            parsed["readAloud"] = True
                        return json.dumps(parsed)
                    elif "a2ui" in parsed and "components" in parsed.get("a2ui", {}):
                        # LLM-wrapped format
                        a2ui_response = {
                            "format": "a2ui",
                            "components": (
                                parsed.get("components") or 
                                parsed["a2ui"].get("components") or 
                                parsed["a2ui"].get("elements", [])
                            )
                        }
                        if wants_read_aloud:
                            a2ui_response["readAloud"] = True
                        return json.dumps(a2ui_response)
                        
            except (json.JSONDecodeError, KeyError):
                pass  # Not JSON, treat as plain text
        
        # If we have tool result but no text, format it
        if not response_text and hasattr(response, '_tool_result'):
            a2ui_response = self._format_tool_result_as_a2ui(
                response._tool_name,
                response._tool_result
            )
            if wants_read_aloud:
                a2ui_response["readAloud"] = True
            return json.dumps(a2ui_response)
        
        # Wrap plain text in A2UI format
        a2ui_response = A2UIBuilder.wrap_text(response_text or "I couldn't generate a response.")
        if wants_read_aloud:
            a2ui_response["readAloud"] = True
        
        return json.dumps(a2ui_response)
    
    def _format_tool_result_as_a2ui(
        self,
        tool_name: str,
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Format tool result as A2UI components."""
        builder = A2UIBuilder.create()
        
        # Generic formatting for any tool
        builder.add_heading(f"📋 {self._format_tool_title(tool_name)}")
        builder.add_divider()
        
        if "error" in result:
            builder.add_status(f"Error: {result['error']}", "error")
        elif isinstance(result, dict):
            # Try to create a nice display for the result
            if "success" in result and result["success"]:
                builder.add_status("Operation completed successfully!", "success")
                builder.add_divider()
            
            # Add result data as formatted content
            for key, value in result.items():
                if key in ("success", "error"):
                    continue
                    
                if isinstance(value, list):
                    # Display list items
                    builder.add_subheading(self._format_key(key))
                    for i, item in enumerate(value[:10]):  # Limit to 10 items
                        if isinstance(item, dict):
                            # Create a card for each item
                            title = item.get("name", item.get("title", f"Item {i+1}"))
                            content_parts = []
                            for k, v in item.items():
                                if k not in ("name", "title"):
                                    content_parts.append(f"**{self._format_key(k)}:** {v}")
                            builder.add_card(str(title), None, "\n".join(content_parts))
                        else:
                            builder.add_body(f"• {item}")
                elif isinstance(value, dict):
                    builder.add_subheading(self._format_key(key))
                    for k, v in value.items():
                        builder.add_body(f"**{self._format_key(k)}:** {v}")
                else:
                    builder.add_body(f"**{self._format_key(key)}:** {value}")
        else:
            builder.add_body(str(result))
        
        return builder.build()
    
    def _format_tool_title(self, name: str) -> str:
        """Format tool name into a display title."""
        if not name:
            return "Results"
        
        # Convert camelCase to Title Case with spaces
        result = []
        for i, c in enumerate(name):
            if i == 0:
                result.append(c.upper())
            elif c.isupper():
                result.append(' ')
                result.append(c)
            else:
                result.append(c)
        
        return ''.join(result) + " Results"
    
    def _format_key(self, key: str) -> str:
        """Format a key into display text."""
        # Convert camelCase/snake_case to Title Case
        result = []
        for i, c in enumerate(key):
            if c == '_':
                result.append(' ')
            elif i > 0 and c.isupper():
                result.append(' ')
                result.append(c)
            elif i == 0:
                result.append(c.upper())
            else:
                result.append(c)
        return ''.join(result)
    
    def _detect_json_request(self, message: str) -> bool:
        """Detect if user wants JSON/tree display format."""
        if not message:
            return False
        
        lower = message.lower()
        patterns = [
            "show in json", "as json", "in json", "json tree",
            "json format", "show json", "display json", "raw json",
            "show as tree", "tree view"
        ]
        return any(p in lower for p in patterns)
    
    def _detect_read_aloud_request(self, message: str) -> bool:
        """Detect if user wants the response read aloud."""
        if not message:
            return False
        
        lower = message.lower().strip()
        patterns = [
            "read results", "read result", "read it", "read that",
            "read response", "read the results", "read out", "read out loud",
            "speak results", "say it", "read aloud", "read this", "and read",
            "say the results", "tell me the results"
        ]
        return any(p in lower for p in patterns)
    
    def _strip_read_aloud_command(self, message: str) -> str:
        """Strip read aloud commands from the message."""
        if not message:
            return ""
        
        # List of phrases to strip (longer phrases first)
        phrases = [
            "and read the results", "read the results", "and read results",
            "read out loud", "tell me the results", "say the results",
            "speak results", "read response", "read results", "read result",
            "read aloud", "and read", "read out", "read this", "read that",
            "read it", "say it"
        ]
        
        result = message
        for phrase in phrases:
            result = re.sub(re.escape(phrase), '', result, flags=re.IGNORECASE)
        
        # Clean up whitespace
        return re.sub(r'\s+', ' ', result).strip()
