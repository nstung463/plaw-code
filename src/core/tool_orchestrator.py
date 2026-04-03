from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

from models.tools import ToolCall, ToolResult
from permissions.adapter import ApprovalAdapter, NoOpApprovalAdapter
from permissions.models import ToolPermissionContext
from permissions.policy import PermissionPolicy
from tools.registry import ToolRegistry

if TYPE_CHECKING:
    from tools.base import BaseTool


def partition_tool_calls(
    tool_calls: list[ToolCall],
    registry: ToolRegistry,
) -> list[tuple[bool, list[ToolCall]]]:
    batches: list[tuple[bool, list[ToolCall]]] = []
    for tool_call in tool_calls:
        tool = registry.get(tool_call.name)
        concurrency_safe = bool(tool and tool.concurrency_safe)
        if concurrency_safe and batches and batches[-1][0]:
            batches[-1][1].append(tool_call)
            continue
        batches.append((concurrency_safe, [tool_call]))
    return batches


def execute_tool_call(
    tool_call: ToolCall,
    registry: ToolRegistry,
    permission_context: ToolPermissionContext | None = None,
    approval_adapter: ApprovalAdapter | None = None,
) -> ToolResult:
    tool = registry.get(tool_call.name)
    if tool is None:
        return ToolResult(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            content=f"Unknown tool: {tool_call.name}",
            is_error=True,
        )

    context = permission_context or ToolPermissionContext()
    adapter = approval_adapter or NoOpApprovalAdapter()
    policy = PermissionPolicy()

    try:
        tool_input = tool.input_model.model_validate(tool_call.arguments)
    except Exception as exc:
        return ToolResult(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            content=str(exc),
            is_error=True,
        )

    decision = policy.has_permissions_to_use_tool(
        tool, tool_input.model_dump(), context
    )

    if decision.behavior.value == "deny":
        return ToolResult(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            content=decision.message or "Permission denied",
            is_error=True,
        )

    if decision.behavior.value == "ask":
        approval_decision = adapter.request_approval(
            tool, tool_input.model_dump(), f"Use {tool.name}?"
        )
        if approval_decision.behavior.value != "allow":
            return ToolResult(
                tool_call_id=tool_call.id,
                name=tool_call.name,
                content=approval_decision.message or "Permission denied",
                is_error=True,
            )

    try:
        result = tool.execute(tool_input)
    except Exception as exc:
        return ToolResult(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            content=str(exc),
            is_error=True,
        )

    return result.model_copy(
        update={"tool_call_id": tool_call.id, "name": tool_call.name},
    )


def execute_tool_calls(
    tool_calls: list[ToolCall],
    registry: ToolRegistry,
    permission_context: ToolPermissionContext | None = None,
    approval_adapter: ApprovalAdapter | None = None,
) -> list[ToolResult]:
    results: list[ToolResult] = []
    for concurrency_safe, batch in partition_tool_calls(tool_calls, registry):
        if concurrency_safe and len(batch) > 1:
            with ThreadPoolExecutor(max_workers=len(batch)) as executor:
                futures = [
                    executor.submit(
                        execute_tool_call,
                        tool_call,
                        registry,
                        permission_context,
                        approval_adapter,
                    )
                    for tool_call in batch
                ]
                results.extend(future.result() for future in futures)
            continue
        results.extend(
            execute_tool_call(
                tool_call,
                registry,
                permission_context,
                approval_adapter,
            )
            for tool_call in batch
        )
    return results
