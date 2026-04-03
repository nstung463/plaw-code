from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from commands.factory import create_default_registry
from commands.router import CommandRouter
from core.query_engine import QueryEngine
from models.messages import Message
from permissions.adapter import ApprovalAdapter, NoOpApprovalAdapter
from permissions.models import ToolPermissionContext
from providers.provider import create_default_provider
from providers.base import Provider
from session.history_store import SessionHistoryStore
from session.metadata_store import SessionMetadataStore


class PlawCodeApp:
    def __init__(
        self,
        data_dir: Path,
        provider: Provider | None = None,
        *,
        workspace_root: Path | None = None,
        model_name: str | None = None,
        max_turns: int = 8,
        system_prompt: str | None = None,
        permission_context: ToolPermissionContext | None = None,
        approval_adapter: ApprovalAdapter | None = None,
    ) -> None:
        self.data_dir = data_dir
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.permission_context = permission_context or ToolPermissionContext()
        self.approval_adapter = approval_adapter or NoOpApprovalAdapter()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.provider = provider or create_default_provider(model_name)
        self.current_model = str(
            getattr(self.provider, "model_name", model_name or "claude-sonnet-4")
        )
        if permission_context is None:
            self.permission_context = self._load_permission_context()
        else:
            self.permission_context = permission_context
        self.history = SessionHistoryStore(self.data_dir / "sessions")
        self.metadata_store = SessionMetadataStore(self.data_dir / "session_metadata")
        self.command_registry = create_default_registry()
        self.command_router = CommandRouter(self.command_registry)
        self.engine = QueryEngine(
            self.provider,
            workspace_root=self.workspace_root,
            max_turns=max_turns,
            system_prompt=system_prompt,
            permission_context=self.permission_context,
            approval_adapter=self.approval_adapter,
        )

    def _permissions_file_path(self) -> Path:
        return self.data_dir / "permissions.json"

    def _load_permission_context(self) -> ToolPermissionContext:
        path = self._permissions_file_path()
        if not path.exists():
            return ToolPermissionContext()
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                return ToolPermissionContext()
            return ToolPermissionContext.model_validate(payload)
        except Exception:
            return ToolPermissionContext()

    def _persist_permission_context(self) -> None:
        path = self._permissions_file_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = self.permission_context.model_dump(mode="json")
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _build_command_context(self, session_id: str | None = None) -> dict[str, Any]:
        return {
            "registry": self.command_registry,
            "history_store": self.history,
            "metadata_store": self.metadata_store,
            "session_id": session_id,
            "provider": self.provider,
            "permission_context": self.permission_context,
            "persist_permissions": self._persist_permission_context,
            "current_model": self.current_model,
            "workspace_root": self.workspace_root,
            "token_budget": self.get_current_budget(),
            "config": {
                "permission_mode": self.permission_context.mode.value,
                "model": self.current_model,
                "workspace_root": str(self.workspace_root),
            },
        }

    def process_input(
        self,
        user_input: str,
        session_id: str | None = None,
    ) -> tuple[str, list[Message], bool]:
        if self.command_router.is_command(user_input):
            context = self._build_command_context(session_id=session_id)
            outputs: list[str] = []
            handled = self.command_router.route(
                user_input,
                context,
                lambda result: outputs.append(result or ""),
            )
            if not handled:
                resolved_session_id = session_id or self.history.create_session_id()
                return (
                    resolved_session_id,
                    [Message(role="system", content=f"Unknown command: {user_input}")],
                    True,
                )
            self.current_model = str(context.get("current_model", self.current_model))
            resolved_session_id = str(context.get("resume_session_id", session_id or self.history.create_session_id()))
            messages = [
                Message(role="system", content=output)
                for output in outputs
                if output
            ]
            return (resolved_session_id, messages, True)
        resolved_session_id, messages = self.run_prompt(user_input, session_id=session_id)
        return (resolved_session_id, messages, False)

    def run_prompt(self, prompt: str, session_id: str | None = None) -> tuple[str, list[Message]]:
        resolved_session_id = session_id or self.history.create_session_id()
        existing_messages = self.history.load(resolved_session_id)
        user_message = Message(role="user", content=prompt)
        self.history.append(resolved_session_id, user_message)
        run_messages = [user_message] if self.engine.has_thread(resolved_session_id) else [*existing_messages, user_message]

        emitted_messages: list[Message] = [user_message]
        for event in self.engine.run(run_messages, thread_id=resolved_session_id):
            if event.message is not None:
                emitted_messages.append(event.message)
                self.history.append(resolved_session_id, event.message)
                continue
            if event.type == "error" and event.error:
                error_message = Message(
                    role="system",
                    content=f"Provider error: {event.error}",
                    metadata={"stop_reason": "provider_error"},
                )
                emitted_messages.append(error_message)
                self.history.append(resolved_session_id, error_message)
        return resolved_session_id, emitted_messages

    def load_history(self, session_id: str) -> list[Message]:
        return self.history.load(session_id)

    def get_current_budget(self):
        """Return latest TokenBudget snapshot, or None if no turns tracked."""
        return self.engine.runtime.token_budget_tracker.get_current_budget()
