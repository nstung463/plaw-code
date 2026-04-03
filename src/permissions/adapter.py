from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from permissions.models import PermissionDecision

if TYPE_CHECKING:
    from rich.console import Console
    from tools.base import BaseTool


class ApprovalAdapter(ABC):
    @abstractmethod
    def request_approval(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        raise NotImplementedError

    @abstractmethod
    async def request_approval_async(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        raise NotImplementedError


class ConsoleApprovalAdapter(ApprovalAdapter):
    def request_approval(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionAllowDecision, PermissionDenyDecision

        print(f"\n[Permission] {description}")
        print(f"Tool: {tool.name}")
        try:
            response = input("Allow? [y/N]: ").strip().lower()
            if response in ("y", "yes"):
                return PermissionAllowDecision()
            return PermissionDenyDecision(
                message="User denied permission",
            )
        except EOFError:
            return PermissionDenyDecision(
                message="No input available",
            )

    async def request_approval_async(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        return self.request_approval(tool, input_data, description)

    def request_approval_rich(
        self,
        console: Console,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionAllowDecision, PermissionDenyDecision
        from rich.panel import Panel
        from rich.prompt import Confirm

        input_str = ", ".join(f"{k}={repr(v)}" for k, v in input_data.items())
        panel = Panel(
            f"[yellow]{description}[/yellow]\n\n"
            f"[cyan]Tool:[/cyan] {tool.name}\n"
            f"[cyan]Input:[/cyan] {input_str}",
            title="[bold red]Permission Required[/bold red]",
            border_style="red",
        )
        console.print(panel)
        try:
            response = Confirm.ask("[bold yellow]Allow this action?[/bold yellow]")
            if response:
                return PermissionAllowDecision()
            return PermissionDenyDecision(message="User denied permission")
        except (EOFError, KeyboardInterrupt):
            return PermissionDenyDecision(message="User cancelled")


class NoOpApprovalAdapter(ApprovalAdapter):
    def request_approval(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionDenyDecision

        return PermissionDenyDecision(message="No-op adapter: permission denied")

    async def request_approval_async(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        return self.request_approval(tool, input_data, description)


class TUIApprovalAdapter(ApprovalAdapter):
    """Approval adapter that shows a Textual modal dialog."""

    def __init__(self, app: Any) -> None:
        self._app = app

    def request_approval(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        import asyncio

        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Should not be called synchronously when loop is running
            from permissions.models import PermissionDenyDecision

            return PermissionDenyDecision(message="TUI adapter requires async context")
        return loop.run_until_complete(
            self.request_approval_async(tool, input_data, description)
        )

    async def request_approval_async(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionAllowDecision, PermissionDenyDecision
        from tui.widgets.permission_dialog import PermissionChoice, PermissionDialog

        choice: PermissionChoice = await self._app.push_screen_wait(
            PermissionDialog(tool.name, description, input_data)
        )
        if choice in (PermissionChoice.ALLOW, PermissionChoice.ALWAYS_ALLOW):
            return PermissionAllowDecision()
        return PermissionDenyDecision(message="User denied in TUI dialog")


class BypassApprovalAdapter(ApprovalAdapter):
    def request_approval(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionAllowDecision

        return PermissionAllowDecision()

    async def request_approval_async(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        description: str,
    ) -> PermissionDecision:
        from permissions.models import PermissionAllowDecision

        return PermissionAllowDecision()
