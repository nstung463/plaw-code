"""Jupyter notebook editing tool."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from models.tools import ToolResult

from .base import BaseTool

try:
    import nbformat
    NBFORMAT_AVAILABLE = True
except ImportError:
    NBFORMAT_AVAILABLE = False


class NotebookEditInput(BaseModel):
    """Input model for NotebookEdit tool."""

    notebook_path: str = Field(description="Path to .ipynb file")
    operation: str = Field(
        description="Operation: 'add', 'update', or 'delete'",
    )
    cell_index: int | None = Field(
        default=None,
        description="Index of cell to modify (for update/delete)",
    )
    cell_type: str = Field(
        default="code",
        description="Cell type: 'code' or 'markdown' (for add/update)",
    )
    content: str | None = Field(
        default=None,
        description="New cell content (for add/update)",
    )


class NotebookEditTool(BaseTool):
    """Edit Jupyter notebook cells."""

    name = "NotebookEdit"
    description = """Edit cells in a Jupyter notebook (.ipynb file).

Use this to:
- Add new code or markdown cells
- Update existing cells
- Delete cells

Args:
    notebook_path: Path to .ipynb file
    operation: "add", "update", or "delete"
    cell_index: Index of cell to modify (for update/delete)
    cell_type: "code" or "markdown" (for add/update)
    content: New cell content (for add/update)

Returns:
    Success message with cell count."""

    input_model = NotebookEditInput

    def __init__(self) -> None:
        """Initialize NotebookEdit tool."""
        super().__init__()
        if not NBFORMAT_AVAILABLE:
            raise ImportError(
                "nbformat is required for NotebookEdit. "
                "Install with: pip install nbformat"
            )

    def execute(self, tool_input: BaseModel) -> ToolResult:
        """Edit notebook synchronously.

        Args:
            tool_input: Validated input model

        Returns:
            ToolResult with operation result
        """
        assert isinstance(tool_input, NotebookEditInput)
        try:
            # Load notebook
            with open(tool_input.notebook_path, encoding="utf-8") as f:
                nb = nbformat.read(f, as_version=4)  # type: ignore[no-untyped-call]

            original_count = len(nb.cells)

            # Perform operation
            if tool_input.operation == "add":
                self._add_cell(nb, tool_input.cell_type, tool_input.content or "")
            elif tool_input.operation == "update":
                if tool_input.cell_index is None:
                    raise ValueError("cell_index required for update operation")
                self._update_cell(
                    nb,
                    tool_input.cell_index,
                    tool_input.cell_type,
                    tool_input.content or "",
                )
            elif tool_input.operation == "delete":
                if tool_input.cell_index is None:
                    raise ValueError("cell_index required for delete operation")
                self._delete_cell(nb, tool_input.cell_index)
            else:
                raise ValueError(f"Unknown operation: {tool_input.operation}")

            # Save notebook
            with open(tool_input.notebook_path, "w", encoding="utf-8") as f:
                nbformat.write(nb, f)  # type: ignore[no-untyped-call]

            new_count = len(nb.cells)
            content = f"Notebook updated: {new_count} cells (was {original_count})"

            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=content,
                is_error=False,
                metadata={
                    "operation": tool_input.operation,
                    "original_count": original_count,
                    "new_count": new_count,
                },
            )

        except Exception as e:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"NotebookEdit error: {str(e)}",
                is_error=True,
                metadata={"error": str(e)},
            )

    def _add_cell(self, nb: Any, cell_type: str, content: str) -> None:
        """Add new cell to end of notebook.

        Args:
            nb: Notebook object
            cell_type: Cell type ('code' or 'markdown')
            content: Cell content
        """
        if cell_type == "code":
            new_cell = nbformat.v4.new_code_cell(content)  # type: ignore[no-untyped-call]
        else:
            new_cell = nbformat.v4.new_markdown_cell(content)  # type: ignore[no-untyped-call]
        nb.cells.append(new_cell)

    def _update_cell(
        self,
        nb: Any,
        cell_index: int,
        cell_type: str,
        content: str,
    ) -> None:
        """Update existing cell.

        Args:
            nb: Notebook object
            cell_index: Index of cell to update
            cell_type: Cell type ('code' or 'markdown')
            content: New cell content
        """
        if not (0 <= cell_index < len(nb.cells)):
            max_index = len(nb.cells) - 1
            raise IndexError(
                f"Cell index {cell_index} out of range (0-{max_index})"
            )

        nb.cells[cell_index]["cell_type"] = cell_type
        nb.cells[cell_index]["source"] = content

    def _delete_cell(self, nb: Any, cell_index: int) -> None:
        """Delete cell by index.

        Args:
            nb: Notebook object
            cell_index: Index of cell to delete
        """
        if not (0 <= cell_index < len(nb.cells)):
            max_index = len(nb.cells) - 1
            raise IndexError(
                f"Cell index {cell_index} out of range (0-{max_index})"
            )

        del nb.cells[cell_index]
