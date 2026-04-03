"""Web search tool using Tavily API."""

from __future__ import annotations

import os

from pydantic import BaseModel, Field

from models.tools import ToolResult

from .base import BaseTool

try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False


class WebSearchInput(BaseModel):
    """Input model for WebSearch tool."""

    query: str = Field(description="Search query string")
    max_results: int = Field(
        default=5,
        description="Number of results to return (1-10)",
        ge=1,
        le=10,
    )
    search_depth: str = Field(
        default="basic",
        description="Search depth: 'basic' or 'advanced'",
    )


class WebSearchTool(BaseTool):
    """Search the web using Tavily API."""

    name = "WebSearch"
    description = """Search the web for information.

Use this tool when you need:
- Current information (news, events, prices)
- Documentation or guides
- Research on topics
- Verifying facts

Args:
    query: Search query string
    max_results: Number of results (1-10, default 5)
    search_depth: "basic" or "advanced" (default "basic")

Returns:
    List of search results with title, URL, and snippet."""

    input_model = WebSearchInput

    def __init__(self, api_key: str | None = None) -> None:
        """Initialize WebSearch tool.

        Args:
            api_key: Tavily API key (default: from TAVILY_API_KEY env var)
        """
        super().__init__()
        if not TAVILY_AVAILABLE:
            raise ImportError(
                "tavily-python is required for WebSearch. "
                "Install with: pip install tavily-python"
            )

        self.api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Tavily API key required. Set TAVILY_API_KEY environment variable "
                "or pass api_key parameter."
            )

        self.client = TavilyClient(api_key=self.api_key)

    def execute(self, tool_input: BaseModel) -> ToolResult:
        """Execute web search synchronously.

        Args:
            tool_input: Validated input model

        Returns:
            ToolResult with search results
        """
        assert isinstance(tool_input, WebSearchInput)
        try:
            # Execute search
            results = self.client.search(
                query=tool_input.query,
                max_results=tool_input.max_results,
                search_depth=tool_input.search_depth,
                include_answer=True,
            )

            # Format output
            output_lines = []

            # Add AI-generated answer if present
            if results.get("answer"):
                output_lines.append(f"**Answer:** {results['answer']}\n")

            # Add search results
            output_lines.append("**Results:**\n")
            for i, result in enumerate(results.get("results", []), 1):
                output_lines.append(
                    f"{i}. [{result['title']}]({result['url']})\n"
                    f"   {result['content']}\n"
                )

            content = "\n".join(output_lines)

            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=content,
                is_error=False,
                metadata={
                    "result_count": len(results.get("results", [])),
                    "search_depth": tool_input.search_depth,
                },
            )

        except Exception as e:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"WebSearch error: {str(e)}",
                is_error=True,
                metadata={"error": str(e)},
            )
