"""A2A Agent implementation.

This agent implements the A2A (Agent-to-Agent) protocol and provides
sample skills for testing the ADK Root Agent.
"""

import json
import logging
import os
import random
import string
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn

# Configure logging
log_level = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title="A2A Agent", version="1.0.0")


# ============================================================================
# Agent Card (Discovery)
# ============================================================================

AGENT_CARD = {
    "name": "Mock Assistant Agent",
    "description": "A mock A2A agent that provides various assistant capabilities for testing.",
    "version": "1.0.0",
    "url": "http://localhost:8082",
    "skills": [
        {
            "id": "analyze-text",
            "name": "Analyze Text",
            "description": "Analyze text for sentiment, key topics, and summary.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to analyze"
                    },
                    "analysisType": {
                        "type": "string",
                        "description": "Type of analysis: sentiment, topics, summary, or all"
                    }
                },
                "required": ["text"]
            }
        },
        {
            "id": "generate-content",
            "name": "Generate Content",
            "description": "Generate content based on a prompt and style.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The prompt for content generation"
                    },
                    "style": {
                        "type": "string",
                        "description": "Writing style: formal, casual, technical, creative"
                    },
                    "maxLength": {
                        "type": "integer",
                        "description": "Maximum length of generated content"
                    }
                },
                "required": ["prompt"]
            }
        },
        {
            "id": "translate-text",
            "name": "Translate Text",
            "description": "Translate text between languages.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to translate"
                    },
                    "sourceLanguage": {
                        "type": "string",
                        "description": "Source language code (e.g., en, es, fr)"
                    },
                    "targetLanguage": {
                        "type": "string",
                        "description": "Target language code (e.g., en, es, fr)"
                    }
                },
                "required": ["text", "targetLanguage"]
            }
        },
        {
            "id": "schedule-task",
            "name": "Schedule Task",
            "description": "Schedule a task for a specific date and time.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "taskName": {
                        "type": "string",
                        "description": "Name of the task"
                    },
                    "description": {
                        "type": "string",
                        "description": "Task description"
                    },
                    "scheduledTime": {
                        "type": "string",
                        "description": "Scheduled date/time (ISO format)"
                    },
                    "priority": {
                        "type": "string",
                        "description": "Task priority: low, medium, high"
                    }
                },
                "required": ["taskName", "scheduledTime"]
            }
        },
        {
            "id": "get-recommendations",
            "name": "Get Recommendations",
            "description": "Get personalized recommendations based on preferences.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Category for recommendations: movies, books, music, products"
                    },
                    "preferences": {
                        "type": "string",
                        "description": "User preferences or previous likes"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of recommendations to return"
                    }
                },
                "required": ["category"]
            }
        }
    ]
}


# ============================================================================
# Skill Implementations
# ============================================================================

def analyze_text(text: str, analysis_type: str = "all") -> Dict[str, Any]:
    """Analyze text for sentiment, topics, and summary."""
    sentiments = ["positive", "negative", "neutral", "mixed"]
    topics = ["technology", "business", "science", "health", "entertainment", "sports"]

    result = {
        "success": True,
        "text_length": len(text),
        "word_count": len(text.split())
    }

    if analysis_type in ("sentiment", "all"):
        result["sentiment"] = {
            "label": random.choice(sentiments),
            "confidence": round(random.uniform(0.7, 0.99), 2),
            "scores": {
                "positive": round(random.uniform(0, 1), 2),
                "negative": round(random.uniform(0, 1), 2),
                "neutral": round(random.uniform(0, 1), 2)
            }
        }

    if analysis_type in ("topics", "all"):
        result["topics"] = random.sample(topics, min(3, len(topics)))

    if analysis_type in ("summary", "all"):
        words = text.split()[:20]
        result["summary"] = " ".join(words) + "..." if len(text.split()) > 20 else text

    return result


def generate_content(prompt: str, style: str = "casual", max_length: int = 200) -> Dict[str, Any]:
    """Generate content based on prompt."""
    styles = {
        "formal": "In accordance with established principles, ",
        "casual": "So basically, ",
        "technical": "From a technical standpoint, ",
        "creative": "Imagine this: "
    }

    prefix = styles.get(style, styles["casual"])

    # Generate mock content
    content = (
        f"{prefix}based on your request about '{prompt}', here's what I found. "
        f"This is a mock generated response that demonstrates the content generation capability. "
        f"In a real implementation, this would use an LLM to generate meaningful content "
        f"tailored to your specific needs and the requested style."
    )

    if len(content) > max_length:
        content = content[:max_length] + "..."

    return {
        "success": True,
        "prompt": prompt,
        "style": style,
        "content": content,
        "length": len(content)
    }


def translate_text(text: str, target_language: str, source_language: str = "en") -> Dict[str, Any]:
    """Mock translation."""
    language_names = {
        "en": "English",
        "es": "Spanish",
        "fr": "French",
        "de": "German",
        "it": "Italian",
        "pt": "Portuguese",
        "ja": "Japanese",
        "zh": "Chinese"
    }

    target_name = language_names.get(target_language, target_language)
    source_name = language_names.get(source_language, source_language)

    # Mock translation by adding a note (real implementation would use translation API)
    translated = f"[{target_name} translation of: {text}]"

    return {
        "success": True,
        "original": text,
        "translated": translated,
        "sourceLanguage": source_name,
        "targetLanguage": target_name,
        "confidence": round(random.uniform(0.85, 0.99), 2)
    }


def schedule_task(
    task_name: str,
    scheduled_time: str,
    description: str = "",
    priority: str = "medium"
) -> Dict[str, Any]:
    """Schedule a task."""
    task_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

    return {
        "success": True,
        "message": f"Task '{task_name}' has been scheduled successfully!",
        "task": {
            "id": task_id,
            "name": task_name,
            "description": description,
            "scheduledTime": scheduled_time,
            "priority": priority,
            "status": "scheduled",
            "createdAt": datetime.now().isoformat()
        }
    }


def get_recommendations(
    category: str,
    preferences: str = "",
    limit: int = 5
) -> Dict[str, Any]:
    """Get recommendations."""
    recommendations_db = {
        "movies": [
            {"name": "The Matrix", "year": 1999, "rating": 8.7},
            {"name": "Inception", "year": 2010, "rating": 8.8},
            {"name": "Interstellar", "year": 2014, "rating": 8.6},
            {"name": "The Shawshank Redemption", "year": 1994, "rating": 9.3},
            {"name": "Pulp Fiction", "year": 1994, "rating": 8.9},
            {"name": "Fight Club", "year": 1999, "rating": 8.8}
        ],
        "books": [
            {"name": "1984", "author": "George Orwell", "rating": 4.5},
            {"name": "To Kill a Mockingbird", "author": "Harper Lee", "rating": 4.6},
            {"name": "The Great Gatsby", "author": "F. Scott Fitzgerald", "rating": 4.2},
            {"name": "Pride and Prejudice", "author": "Jane Austen", "rating": 4.4},
            {"name": "The Catcher in the Rye", "author": "J.D. Salinger", "rating": 4.0}
        ],
        "music": [
            {"name": "Bohemian Rhapsody", "artist": "Queen", "genre": "Rock"},
            {"name": "Imagine", "artist": "John Lennon", "genre": "Pop"},
            {"name": "Stairway to Heaven", "artist": "Led Zeppelin", "genre": "Rock"},
            {"name": "Hotel California", "artist": "Eagles", "genre": "Rock"},
            {"name": "Billie Jean", "artist": "Michael Jackson", "genre": "Pop"}
        ],
        "products": [
            {"name": "Wireless Headphones", "price": 149.99, "rating": 4.5},
            {"name": "Smart Watch", "price": 299.99, "rating": 4.3},
            {"name": "Portable Speaker", "price": 79.99, "rating": 4.4},
            {"name": "E-Reader", "price": 129.99, "rating": 4.6},
            {"name": "Fitness Tracker", "price": 89.99, "rating": 4.2}
        ]
    }

    items = recommendations_db.get(category.lower(), [])
    selected = random.sample(items, min(limit, len(items)))

    return {
        "success": True,
        "category": category,
        "preferences": preferences,
        "recommendations": selected,
        "totalFound": len(selected)
    }


# Skill handlers mapping
SKILL_HANDLERS = {
    "analyze-text": analyze_text,
    "generate-content": generate_content,
    "translate-text": translate_text,
    "schedule-task": schedule_task,
    "get-recommendations": get_recommendations
}


# ============================================================================
# A2A Protocol Handlers
# ============================================================================

def handle_tasks_send(params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle tasks/send request."""
    skill_id = params.get("skillId")
    message = params.get("message", {})

    # Extract parameters from message parts
    task_params = {}
    parts = message.get("parts", [])
    for part in parts:
        if part.get("type") == "data":
            task_params = part.get("data", {})
            break

    if skill_id not in SKILL_HANDLERS:
        return {
            "id": str(uuid.uuid4()),
            "status": "failed",
            "error": f"Unknown skill: {skill_id}"
        }

    handler = SKILL_HANDLERS[skill_id]

    try:
        # Map camelCase to snake_case
        mapped_params = {}
        param_mapping = {
            "analysisType": "analysis_type",
            "maxLength": "max_length",
            "sourceLanguage": "source_language",
            "targetLanguage": "target_language",
            "taskName": "task_name",
            "scheduledTime": "scheduled_time"
        }

        for key, value in task_params.items():
            mapped_key = param_mapping.get(key, key)
            mapped_params[mapped_key] = value

        result = handler(**mapped_params)

        return {
            "id": str(uuid.uuid4()),
            "status": "completed",
            "artifacts": [{
                "parts": [{
                    "type": "data",
                    "data": result,
                    "mimeType": "application/json"
                }]
            }]
        }

    except Exception as e:
        logger.error(f"Error executing skill {skill_id}: {e}")
        return {
            "id": str(uuid.uuid4()),
            "status": "failed",
            "error": str(e)
        }


METHOD_HANDLERS = {
    "tasks/send": handle_tasks_send,
    "tasks/get": lambda p: {"status": "completed"},
    "tasks/cancel": lambda p: {"status": "cancelled"}
}


@app.get("/.well-known/agent.json")
async def agent_card():
    """Return the agent card for discovery."""
    return JSONResponse(AGENT_CARD)


@app.post("/a2a")
async def a2a_endpoint(request: Request):
    """A2A JSON-RPC endpoint."""
    try:
        body = await request.json()
        logger.info(f"A2A Request: {body}")

        method = body.get("method")
        params = body.get("params", {})
        req_id = body.get("id")

        if method not in METHOD_HANDLERS:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            })

        result = METHOD_HANDLERS[method](params)

        response = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": result
        }

        logger.info(f"A2A Response: {response}")
        return JSONResponse(response)

    except Exception as e:
        logger.error(f"Error processing A2A request: {e}")
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32603,
                "message": str(e)
            }
        })


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "name": AGENT_CARD["name"],
        "status": "running",
        "skills": len(AGENT_CARD["skills"])
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


class A2AAgent:
    """A2A Agent class for programmatic use."""

    def __init__(self, port: int = 8082):
        self.port = port

    def run(self):
        """Run the agent."""
        uvicorn.run(app, host="0.0.0.0", port=self.port)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="A2A Agent")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("A2A_AGENT_PORT", "8082")),
        help="Port to run on (default: 8082)"
    )
    args = parser.parse_args()

    logger.info(f"Starting A2A Agent on port {args.port}")
    logger.info(f"Available skills: {', '.join(SKILL_HANDLERS.keys())}")

    uvicorn.run(app, host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
