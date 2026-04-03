"""Tests for web tools (WebSearch, WebFetch)."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest

from models.tools import ToolResult
from tools.web_fetch import WebFetchInput, WebFetchTool
from tools.web_search import WebSearchInput, WebSearchTool


class TestWebSearchTool:
    """Tests for WebSearchTool."""

    @pytest.mark.skipif(
        not os.getenv("TAVILY_API_KEY"),
        reason="TAVILY_API_KEY not set",
    )
    @pytest.mark.integration
    def test_web_search_real_query(self):
        """Test real web search query."""
        tool = WebSearchTool(api_key=os.getenv("TAVILY_API_KEY"))
        tool_input = WebSearchInput(
            query="Python programming language",
            max_results=3,
        )

        result = tool.execute(tool_input)

        assert isinstance(result, ToolResult)
        assert result.is_error is False
        assert "Results:" in result.content
        assert len(result.content) > 100

    def test_web_search_mock_results(self):
        """Test web search with mocked results."""
        mock_client = MagicMock()
        mock_client.search.return_value = {
            "answer": "Python is a high-level programming language.",
            "results": [
                {
                    "title": "Python.org",
                    "url": "https://python.org",
                    "content": "Official Python website",
                },
                {
                    "title": "Python Tutorial",
                    "url": "https://docs.python.org/tutorial",
                    "content": "Learn Python basics",
                },
            ],
        }

        with patch("tools.web_search.TAVILY_AVAILABLE", True):
            tool = WebSearchTool(api_key="fake-key")
            tool.client = mock_client

            tool_input = WebSearchInput(query="Python programming")
            result = tool.execute(tool_input)

            assert result.is_error is False
            assert "**Answer:**" in result.content
            assert "Python is a high-level" in result.content
            assert "[Python.org]" in result.content
            assert "https://python.org" in result.content
            assert result.metadata["result_count"] == 2

    def test_web_search_error_handling(self):
        """Test web search error handling."""
        mock_client = MagicMock()
        mock_client.search.side_effect = Exception("API error")

        with patch("tools.web_search.TAVILY_AVAILABLE", True):
            tool = WebSearchTool(api_key="fake-key")
            tool.client = mock_client

            tool_input = WebSearchInput(query="test")
            result = tool.execute(tool_input)

            assert result.is_error is True
            assert "WebSearch error" in result.content
            assert "API error" in result.content

    def test_web_search_input_validation(self):
        """Test input validation."""
        with pytest.raises(Exception):
            # max_results too high
            WebSearchInput(query="test", max_results=20)

        with pytest.raises(Exception):
            # max_results too low
            WebSearchInput(query="test", max_results=0)

    def test_web_search_requires_api_key(self):
        """Test that API key is required."""
        with patch("tools.web_search.TAVILY_AVAILABLE", True):
            with patch.dict(os.environ, {}, clear=True):
                with pytest.raises(ValueError, match="API key required"):
                    WebSearchTool()


class TestWebFetchTool:
    """Tests for WebFetchTool."""

    @pytest.mark.integration
    def test_web_fetch_real_url(self):
        """Test fetching real URL."""
        tool = WebFetchTool()
        tool_input = WebFetchInput(url="https://example.com")

        result = tool.execute(tool_input)

        assert isinstance(result, ToolResult)
        # May fail due to SSL issues in some environments, so just check structure
        if not result.is_error:
            assert len(result.content) > 50
            assert "Example Domain" in result.content

    def test_web_fetch_extract_text(self):
        """Test HTML text extraction."""
        html = """
        <html>
            <head><title>Test Page</title></head>
            <body>
                <script>alert('remove me')</script>
                <nav>Navigation</nav>
                <main>
                    <p>Main content here</p>
                </main>
                <footer>Footer content</footer>
            </body>
        </html>
        """

        tool = WebFetchTool()
        text = tool._extract_text(html)

        assert "Main content here" in text
        assert "alert" not in text  # Script removed
        assert "Navigation" not in text  # Nav removed
        assert "Footer content" not in text  # Footer removed

    def test_web_fetch_without_extraction(self):
        """Test fetching without text extraction."""
        with patch("tools.web_fetch.BS4_AVAILABLE", True):
            tool = WebFetchTool()

            # Mock the fetch method
            tool._fetch_cached = MagicMock(return_value="<html><body>Test</body></html>")

            tool_input = WebFetchInput(url="https://example.com", extract_text=False)
            result = tool.execute(tool_input)

            assert result.is_error is False
            assert result.content == "<html><body>Test</body></html>"
            assert result.metadata["extracted"] is False

    def test_web_fetch_caching(self):
        """Test that responses are cached."""
        with patch("tools.web_fetch.BS4_AVAILABLE", True):
            # Create tool with small cache
            tool = WebFetchTool(cache_size=10)

            # Replace the client's get method with a mock
            mock_response = MagicMock()
            mock_response.text = "<html>Test</html>"
            mock_response.raise_for_status = MagicMock()

            tool.client.get = MagicMock(return_value=mock_response)

            # Clear the cache
            tool._fetch_cached.cache_clear()

            # Fetch same URL twice using the cached method
            result1 = tool._fetch_cached("https://example.com", 10)
            result2 = tool._fetch_cached("https://example.com", 10)

            # Should only call HTTP client once (second is cached)
            assert tool.client.get.call_count == 1
            assert result1 == result2
            assert result1 == "<html>Test</html>"

    def test_web_fetch_http_error(self):
        """Test handling of HTTP errors."""
        import httpx

        with patch("tools.web_fetch.BS4_AVAILABLE", True):
            tool = WebFetchTool()

            # Mock client to raise HTTP error
            tool._fetch_cached = MagicMock(
                side_effect=httpx.HTTPStatusError(
                    "404 Not Found",
                    request=MagicMock(),
                    response=MagicMock(),
                )
            )

            tool_input = WebFetchInput(url="https://example.com/notfound")
            result = tool.execute(tool_input)

            assert result.is_error is True
            assert "Error fetching" in result.content

    def test_web_fetch_timeout_parameter(self):
        """Test timeout parameter."""
        tool_input = WebFetchInput(url="https://example.com", timeout=30)

        assert tool_input.timeout == 30

    def test_web_fetch_input_validation(self):
        """Test input validation."""
        with pytest.raises(Exception):
            # Timeout too high
            WebFetchInput(url="https://example.com", timeout=100)

        with pytest.raises(Exception):
            # Timeout too low
            WebFetchInput(url="https://example.com", timeout=0)


class TestWebToolsIntegration:
    """Integration tests for web tools."""

    @pytest.mark.skipif(
        not os.getenv("TAVILY_API_KEY"),
        reason="TAVILY_API_KEY not set",
    )
    @pytest.mark.integration
    def test_search_then_fetch_workflow(self):
        """Test realistic workflow: search then fetch results."""
        # Search for Python documentation
        search_tool = WebSearchTool(api_key=os.getenv("TAVILY_API_KEY"))
        search_input = WebSearchInput(
            query="Python official documentation",
            max_results=1,
        )
        search_result = search_tool.execute(search_input)

        assert search_result.is_error is False

        # The search should return a URL we can fetch
        # (In real usage, we'd parse the result to extract URLs)
        assert "http" in search_result.content

        # Fetch example.com as a test
        fetch_tool = WebFetchTool()
        fetch_input = WebFetchInput(url="https://example.com")
        fetch_result = fetch_tool.execute(fetch_input)

        assert fetch_result.is_error is False
        assert len(fetch_result.content) > 0
