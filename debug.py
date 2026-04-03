from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

from src.core.app import PlawCodeApp
from src.permissions.adapter import BypassApprovalAdapter
from src.permissions.models import PermissionMode, ToolPermissionContext
from src.providers.provider import OpenRouterProvider


def main() -> int:
	# Mirror CLI behavior so local .env API keys are available.
	load_dotenv()
	prompt = "List all file we have."
	runtime = PlawCodeApp(
		Path.home() / ".plaw-code",
		workspace_root=Path.cwd(),
		provider=OpenRouterProvider(),
		approval_adapter=BypassApprovalAdapter(),
		permission_context=ToolPermissionContext(mode=PermissionMode.BYPASS_PERMISSIONS),
	)

	def normalized_messages(messages: list[object]) -> list[tuple[str, str]]:
		collapsed: list[tuple[str, str]] = []
		for message in messages:
			role = str(getattr(message, "role", "")).strip()
			raw_content = str(getattr(message, "content", ""))
			if not role or not raw_content.strip():
				continue
			if role == "assistant" and collapsed and collapsed[-1][0] == "assistant":
				prev_role, prev_content = collapsed[-1]
				collapsed[-1] = (prev_role, f"{prev_content}{raw_content}")
				continue
			collapsed.append((role, raw_content))
		return collapsed

	def run_once(app: PlawCodeApp) -> tuple[str, list[object], bool]:
		provider_name = type(app.provider).__name__
		model_name = getattr(app.provider, "model_name", "<none>")
		print(f"provider: {provider_name}")
		print(f"model: {model_name}")
		resolved_session_id, messages, handled_as_command = app.process_input(prompt)
		print(f"session: {resolved_session_id}")
		print(f"handled_as_command: {handled_as_command}")
		for role, content in normalized_messages(messages):
			print(f"{role}: {content.strip()}")
		return resolved_session_id, messages, handled_as_command

	def has_provider_error(messages: list[object]) -> bool:
		for message in messages:
			role = getattr(message, "role", "")
			content = str(getattr(message, "content", ""))
			if role == "system" and content.startswith("Provider error:"):
				return True
		return False

	_, messages, _ = run_once(runtime)
	if has_provider_error(messages):
		print("diagnostic: OpenRouter request failed. No backup provider retry is enabled.")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
