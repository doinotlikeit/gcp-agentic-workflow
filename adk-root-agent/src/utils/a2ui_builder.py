"""A2UI (Agent-to-UI) metadata builder utility."""

from typing import Any, Dict, List, Optional
import json


class A2UIBuilder:
    """Builder for creating A2UI metadata structures."""
    
    def __init__(self):
        self._components: List[Dict[str, Any]] = []
    
    @classmethod
    def create(cls) -> "A2UIBuilder":
        """Create a new A2UIBuilder instance."""
        return cls()
    
    @classmethod
    def wrap_text(cls, text: str) -> Dict[str, Any]:
        """Wrap plain text in A2UI format."""
        return cls.create().add_text(text, "body", "left").build()
    
    def add_card(
        self,
        title: str,
        subtitle: Optional[str] = None,
        content: str = ""
    ) -> "A2UIBuilder":
        """Add a Card component."""
        card = {
            "type": "card",
            "title": title,
            "content": content
        }
        if subtitle:
            card["subtitle"] = subtitle
        self._components.append(card)
        return self
    
    def add_text(
        self,
        content: str,
        variant: str = "body",
        align: str = "left"
    ) -> "A2UIBuilder":
        """Add a Text component."""
        self._components.append({
            "type": "text",
            "content": content,
            "variant": variant,
            "align": align
        })
        return self
    
    def add_heading(self, content: str) -> "A2UIBuilder":
        """Add a heading text."""
        return self.add_text(content, "heading", "left")
    
    def add_subheading(self, content: str) -> "A2UIBuilder":
        """Add a subheading text."""
        return self.add_text(content, "subheading", "left")
    
    def add_body(self, content: str) -> "A2UIBuilder":
        """Add body text."""
        return self.add_text(content, "body", "left")
    
    def add_caption(self, content: str) -> "A2UIBuilder":
        """Add caption text."""
        return self.add_text(content, "caption", "left")
    
    def add_grid(
        self,
        columns: int,
        items: List[Dict[str, Any]]
    ) -> "A2UIBuilder":
        """Add a Grid component."""
        self._components.append({
            "type": "grid",
            "columns": columns,
            "items": items
        })
        return self
    
    def add_button(
        self,
        label: str,
        action: str,
        variant: str = "primary"
    ) -> "A2UIBuilder":
        """Add a Button component."""
        self._components.append({
            "type": "button",
            "label": label,
            "action": action,
            "variant": variant
        })
        return self
    
    def add_image(
        self,
        src: str,
        alt: Optional[str] = None,
        caption: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None
    ) -> "A2UIBuilder":
        """Add an Image component."""
        image = {"type": "image", "src": src}
        if alt:
            image["alt"] = alt
        if caption:
            image["caption"] = caption
        if width:
            image["width"] = width
        if height:
            image["height"] = height
        self._components.append(image)
        return self
    
    def add_image_gallery(
        self,
        images: List[str],
        alt: Optional[str] = None,
        max_images: int = 6,
        columns: int = 3
    ) -> "A2UIBuilder":
        """Add an Image Gallery component."""
        gallery = {
            "type": "image-gallery",
            "images": images,
            "maxImages": max_images,
            "columns": columns
        }
        if alt:
            gallery["alt"] = alt
        self._components.append(gallery)
        return self
    
    def add_list(
        self,
        items: List[str],
        ordered: bool = False
    ) -> "A2UIBuilder":
        """Add a List component."""
        self._components.append({
            "type": "list",
            "items": items,
            "ordered": ordered
        })
        return self
    
    def add_divider(self) -> "A2UIBuilder":
        """Add a Divider component."""
        self._components.append({"type": "divider"})
        return self
    
    def add_json_data(
        self,
        label: str,
        data: Any
    ) -> "A2UIBuilder":
        """Add a JSON data display component."""
        self._components.append({
            "type": "json",
            "label": label,
            "data": data
        })
        return self
    
    def add_json_tree(
        self,
        label: Optional[str],
        data: Any,
        mode: str = "both",
        collapsed: bool = True
    ) -> "A2UIBuilder":
        """Add a JSON tree view component."""
        json_component = {
            "type": "json",
            "data": data,
            "mode": mode,
            "collapsed": collapsed
        }
        if label:
            json_component["label"] = label
        self._components.append(json_component)
        return self
    
    def add_table(
        self,
        headers: List[str],
        rows: List[List[Any]],
        page_size: int = 10,
        sortable: bool = True,
        filterable: bool = False,
        pagination: Optional[bool] = None
    ) -> "A2UIBuilder":
        """Add a Table component with pagination."""
        table = {
            "type": "table",
            "headers": headers,
            "rows": rows,
            "pageSize": page_size,
            "sortable": sortable,
            "filterable": filterable
        }
        if pagination is not None:
            table["pagination"] = pagination
        self._components.append(table)
        return self
    
    def add_filterable_table(
        self,
        headers: List[str],
        rows: List[List[Any]],
        page_size: int = 10
    ) -> "A2UIBuilder":
        """Add a searchable/filterable table."""
        return self.add_table(
            headers, rows, page_size,
            sortable=True, filterable=True
        )
    
    def add_status(
        self,
        message: str,
        status: str
    ) -> "A2UIBuilder":
        """Add a Status message with icon.
        
        Args:
            message: Status message text
            status: Status type - "success", "error", "warning", or "info"
        """
        self._components.append({
            "type": "status",
            "message": message,
            "status": status
        })
        return self
    
    def build(self) -> Dict[str, Any]:
        """Build the final A2UI metadata structure."""
        metadata = {
            "format": "a2ui",
            "version": "1.0",
            "components": self._components
        }
        
        # Check if any component is a JSON tree - mark for direct send
        has_json_tree = any(c.get("type") == "json" for c in self._components)
        if has_json_tree:
            metadata["__a2ui_direct__"] = True
        
        return metadata
    
    def build_as_string(self) -> str:
        """Build and convert to JSON string."""
        try:
            return json.dumps(self.build())
        except Exception:
            return '{"error": "Failed to serialize A2UI metadata"}'
