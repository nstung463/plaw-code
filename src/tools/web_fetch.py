"""Web fetch tool for downloading URL content."""

from __future__ import annotations

from functools import lru_cache

import httpx
from pydantic import BaseModel, Field

from models.tools import ToolResult

from .base import BaseTool

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


class WebFetchInput(BaseModel):
    """Input model for WebFetch tool."""

    url: str = Field(description="The URL to fetch")
    extract_text: bool = Field(
        default=True,
        description="If True, extract main text content (default True)",
    )
    timeout: int = Field(
        default=10,
        description="Request timeout in seconds (default 10)",
        ge=1,
        le=60,
    )


class WebFetchTool(BaseTool):
    """Fetch content from a URL."""

    name = "WebFetch"
    description = """Fetch and extract content from a URL.

Use this tool to:
- Read documentation
- Fetch API responses
- Download text content
- Check website status

Args:
    url: The URL to fetch
    extract_text: If True, extract main text content (default True)
    timeout: Request timeout in seconds (default 10)

Returns:
    Text content from the URL, or raw HTML if extract_text=False."""

    input_model = WebFetchInput

    def __init__(self, cache_size: int = 100) -> None:
        """Initialize WebFetch tool.

        Args:
            cache_size: Number of responses to cache (default 100)
        """
        super().__init__()
        if not BS4_AVAILABLE:
            raise ImportError(
                "beautifulsoup4 is required for WebFetch. "
                "Install with: pip install beautifulsoup4"
            )

        self.client = httpx.Client(
            timeout=10.0,
            follow_redirects=True,
            headers={"User-Agent": "ClaudeCode/1.0"},
        )
        # Cache responses to avoid duplicate fetches
        self._fetch_cached = lru_cache(maxsize=cache_size)(self._fetch_url)

    def _fetch_url(self, url: str, timeout: int) -> str:
        """Fetch URL and return raw HTML.

        Args:
            url: URL to fetch
            timeout: Timeout in seconds

        Returns:
            Raw HTML content
        """
        response = self.client.get(url, timeout=timeout)
        response.raise_for_status()
        return response.text

    def _extract_text(self, html: str) -> str:
        """Extract main text content from HTML.

        Args:
            html: Raw HTML

        Returns:
            Extracted text content
        """
        soup = BeautifulSoup(html, "html.parser")

        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # Get text
        text = soup.get_text()

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = "\n".join(chunk for chunk in chunks if chunk)

        return text

    def execute(self, tool_input: BaseModel) -> ToolResult:
        """Fetch URL synchronously.

        Args:
            tool_input: Validated input model

        Returns:
            ToolResult with fetched content
        """
        assert isinstance(tool_input, WebFetchInput)
        try:
            # Fetch URL
            html = self._fetch_cached(tool_input.url, tool_input.timeout)

            # Extract text if requested
            if tool_input.extract_text:
                content = self._extract_text(html)
            else:
                content = html

            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=content,
                is_error=False,
                metadata={
                    "url": tool_input.url,
                    "content_length": len(content),
                    "extracted": tool_input.extract_text,
                },
            )

        except httpx.HTTPError as e:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Error fetching {tool_input.url}: {str(e)}",
                is_error=True,
                metadata={"error": str(e)},
            )
        except Exception as e:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"WebFetch error: {str(e)}",
                is_error=True,
                metadata={"error": str(e)},
            )
