"""Tests for NotebookEdit tool."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from models.tools import ToolResult
from tools.notebook_edit import NotebookEditInput, NotebookEditTool

# Skip all tests if nbformat not available
pytest.importorskip("nbformat")

import nbformat  # noqa: E402


@pytest.fixture
def sample_notebook(tmp_path):
    """Create sample notebook for testing."""
    nb = nbformat.v4.new_notebook()
    nb.cells = [
        nbformat.v4.new_code_cell("print('hello')"),
        nbformat.v4.new_markdown_cell("# Title"),
        nbformat.v4.new_code_cell("x = 42"),
    ]

    notebook_path = tmp_path / "test.ipynb"
    with open(notebook_path, "w", encoding="utf-8") as f:
        nbformat.write(nb, f)

    return notebook_path


class TestNotebookEditTool:
    """Tests for NotebookEditTool."""

    def test_add_code_cell(self, sample_notebook):
        """Test adding a new code cell."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="add",
            cell_type="code",
            content="print('new cell')",
        )

        result = tool.execute(tool_input)

        assert isinstance(result, ToolResult)
        assert result.is_error is False
        assert "4 cells" in result.content
        assert result.metadata["new_count"] == 4

        # Verify cell was added
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert len(nb.cells) == 4
        assert nb.cells[-1]["cell_type"] == "code"
        assert nb.cells[-1]["source"] == "print('new cell')"

    def test_add_markdown_cell(self, sample_notebook):
        """Test adding a new markdown cell."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="add",
            cell_type="markdown",
            content="## New Section",
        )

        result = tool.execute(tool_input)

        assert result.is_error is False

        # Verify cell was added
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert len(nb.cells) == 4
        assert nb.cells[-1]["cell_type"] == "markdown"
        assert nb.cells[-1]["source"] == "## New Section"

    def test_update_cell(self, sample_notebook):
        """Test updating an existing cell."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="update",
            cell_index=0,
            cell_type="code",
            content="print('updated')",
        )

        result = tool.execute(tool_input)

        assert result.is_error is False
        assert result.metadata["operation"] == "update"

        # Verify cell was updated
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert nb.cells[0]["source"] == "print('updated')"

    def test_update_cell_change_type(self, sample_notebook):
        """Test updating cell and changing its type."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="update",
            cell_index=0,
            cell_type="markdown",
            content="# Now a markdown cell",
        )

        result = tool.execute(tool_input)

        assert result.is_error is False

        # Verify cell type was changed
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert nb.cells[0]["cell_type"] == "markdown"
        assert nb.cells[0]["source"] == "# Now a markdown cell"

    def test_delete_cell(self, sample_notebook):
        """Test deleting a cell."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="delete",
            cell_index=1,
        )

        result = tool.execute(tool_input)

        assert result.is_error is False
        assert "2 cells" in result.content
        assert result.metadata["new_count"] == 2

        # Verify cell was deleted
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert len(nb.cells) == 2
        # Middle cell (markdown "# Title") should be gone
        assert nb.cells[0]["source"] == "print('hello')"
        assert nb.cells[1]["source"] == "x = 42"

    def test_update_without_cell_index(self, sample_notebook):
        """Test that update requires cell_index."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="update",
            cell_index=None,
            content="test",
        )

        result = tool.execute(tool_input)

        assert result.is_error is True
        assert "cell_index required" in result.content

    def test_delete_without_cell_index(self, sample_notebook):
        """Test that delete requires cell_index."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="delete",
            cell_index=None,
        )

        result = tool.execute(tool_input)

        assert result.is_error is True
        assert "cell_index required" in result.content

    def test_invalid_cell_index(self, sample_notebook):
        """Test error on invalid cell index."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="update",
            cell_index=99,
            content="test",
        )

        result = tool.execute(tool_input)

        assert result.is_error is True
        assert "out of range" in result.content

    def test_unknown_operation(self, sample_notebook):
        """Test error on unknown operation."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="invalid_op",
        )

        result = tool.execute(tool_input)

        assert result.is_error is True
        assert "Unknown operation" in result.content

    def test_notebook_not_found(self, tmp_path):
        """Test error when notebook file doesn't exist."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(tmp_path / "nonexistent.ipynb"),
            operation="add",
            content="test",
        )

        result = tool.execute(tool_input)

        assert result.is_error is True

    def test_add_cell_with_empty_content(self, sample_notebook):
        """Test adding cell with no content."""
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="add",
            cell_type="code",
            content=None,
        )

        result = tool.execute(tool_input)

        assert result.is_error is False

        # Verify empty cell was added
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert len(nb.cells) == 4
        assert nb.cells[-1]["source"] == ""

    def test_preserves_notebook_metadata(self, sample_notebook):
        """Test that notebook metadata is preserved."""
        # Add some metadata to the notebook
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        nb.metadata["custom_field"] = "test_value"
        with open(sample_notebook, "w", encoding="utf-8") as f:
            nbformat.write(nb, f)

        # Modify the notebook
        tool = NotebookEditTool()
        tool_input = NotebookEditInput(
            notebook_path=str(sample_notebook),
            operation="add",
            content="test",
        )
        tool.execute(tool_input)

        # Verify metadata preserved
        with open(sample_notebook, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        assert nb.metadata.get("custom_field") == "test_value"


class TestNotebookEditInput:
    """Tests for NotebookEditInput validation."""

    def test_valid_input_add(self):
        """Test valid input for add operation."""
        input_data = NotebookEditInput(
            notebook_path="/path/to/notebook.ipynb",
            operation="add",
            cell_type="code",
            content="print('test')",
        )

        assert input_data.operation == "add"
        assert input_data.cell_type == "code"
        assert input_data.content == "print('test')"

    def test_valid_input_delete(self):
        """Test valid input for delete operation."""
        input_data = NotebookEditInput(
            notebook_path="/path/to/notebook.ipynb",
            operation="delete",
            cell_index=0,
        )

        assert input_data.operation == "delete"
        assert input_data.cell_index == 0

    def test_defaults(self):
        """Test default values."""
        input_data = NotebookEditInput(
            notebook_path="/path/to/notebook.ipynb",
            operation="add",
        )

        assert input_data.cell_type == "code"  # Default
        assert input_data.content is None  # Default
        assert input_data.cell_index is None  # Default
