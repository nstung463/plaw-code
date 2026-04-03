import pytest
from pydantic import BaseModel

from core.tool_orchestrator import execute_tool_call
from models.tools import ToolCall, ToolResult
from permissions.adapter import NoOpApprovalAdapter
from permissions.models import (
    PermissionBehavior,
    PermissionMode,
    ToolPermissionContext,
)
from permissions.policy import PermissionPolicy
from tools.base import BaseTool
from tools.registry import ToolRegistry


class DummyInput(BaseModel):
    value: str = "ok"


class ReadTool(BaseTool):
    name = "read"
    description = "read"
    input_model = DummyInput
    concurrency_safe = True

    def execute(self, tool_input: BaseModel) -> ToolResult:
        return ToolResult(tool_call_id="1", name=self.name, content="read content")


class WriteTool(BaseTool):
    name = "write"
    description = "write"
    input_model = DummyInput
    concurrency_safe = False

    def execute(self, tool_input: BaseModel) -> ToolResult:
        return ToolResult(tool_call_id="2", name=self.name, content="written")


class BashTool(BaseTool):
    name = "Bash"
    description = "bash"
    input_model = DummyInput
    concurrency_safe = False

    def execute(self, tool_input: BaseModel) -> ToolResult:
        return ToolResult(tool_call_id="3", name=self.name, content="bash output")


def test_permission_policy_ask_for_unknown_tool():
    policy = PermissionPolicy()
    context = ToolPermissionContext()
    tool = ReadTool()

    decision = policy.has_permissions_to_use_tool(tool, {}, context)

    assert decision.behavior == PermissionBehavior.ASK


def test_permission_policy_bypass_allows_all():
    policy = PermissionPolicy()
    context = ToolPermissionContext(mode=PermissionMode.BYPASS_PERMISSIONS)
    tool = WriteTool()

    decision = policy.has_permissions_to_use_tool(tool, {}, context)

    assert decision.behavior == PermissionBehavior.ALLOW


def test_permission_policy_deny_blocks_tool():
    policy = PermissionPolicy()
    context = ToolPermissionContext(always_deny_rules={"userSettings": ["write"]})
    tool = WriteTool()

    decision = policy.has_permissions_to_use_tool(tool, {}, context)

    assert decision.behavior == PermissionBehavior.DENY


def test_permission_policy_content_deny_blocks_matching_bash_command():
    policy = PermissionPolicy()
    context = ToolPermissionContext(
        always_deny_rules={"userSettings": ["Bash(rm -rf:*)"]}
    )
    tool = BashTool()

    decision = policy.has_permissions_to_use_tool(
        tool,
        {"command": "rm -rf /tmp/demo"},
        context,
    )

    assert decision.behavior == PermissionBehavior.DENY


def test_permission_policy_content_ask_matches_bash_prefix():
    policy = PermissionPolicy()
    context = ToolPermissionContext(
        always_ask_rules={"userSettings": ["Bash(npm publish:*)"]}
    )
    tool = BashTool()

    decision = policy.has_permissions_to_use_tool(
        tool,
        {"command": "npm publish --tag beta"},
        context,
    )

    assert decision.behavior == PermissionBehavior.ASK


def test_permission_policy_bypass_does_not_override_content_ask_rule():
    policy = PermissionPolicy()
    context = ToolPermissionContext(
        mode=PermissionMode.BYPASS_PERMISSIONS,
        always_ask_rules={"userSettings": ["Bash(npm publish:*)"]},
    )
    tool = BashTool()

    decision = policy.has_permissions_to_use_tool(
        tool,
        {"command": "npm publish --access public"},
        context,
    )

    assert decision.behavior == PermissionBehavior.ASK


def test_permission_policy_always_allow():
    policy = PermissionPolicy()
    context = ToolPermissionContext(always_allow_rules={"userSettings": ["read"]})
    tool = ReadTool()

    decision = policy.has_permissions_to_use_tool(tool, {}, context)

    assert decision.behavior == PermissionBehavior.ALLOW


def test_permission_policy_dont_ask_denies_when_no_rule_or_mode_allow():
    policy = PermissionPolicy()
    context = ToolPermissionContext(mode=PermissionMode.DONT_ASK)
    tool = ReadTool()

    decision = policy.has_permissions_to_use_tool(tool, {}, context)

    assert decision.behavior == PermissionBehavior.DENY


def test_permission_policy_git_path_triggers_ask():
    policy = PermissionPolicy()
    context = ToolPermissionContext()
    tool = BashTool()

    decision = policy.check_path_safety(
        tool, {"command": "git -C /home/user/.git status"}
    )

    assert decision is not None
    assert decision.behavior == PermissionBehavior.ASK


def test_permission_policy_safe_path_passes():
    policy = PermissionPolicy()
    context = ToolPermissionContext()
    tool = BashTool()

    decision = policy.check_path_safety(tool, {"command": "ls /tmp"})

    assert decision is None


def test_execute_tool_call_with_bypass_permissions():
    registry = ToolRegistry([WriteTool()])
    context = ToolPermissionContext(mode=PermissionMode.BYPASS_PERMISSIONS)
    tool_call = ToolCall(id="1", name="write", arguments={})

    result = execute_tool_call(tool_call, registry, context, NoOpApprovalAdapter())

    assert not result.is_error
    assert result.content == "written"


def test_execute_tool_call_permission_denied():
    registry = ToolRegistry([WriteTool()])
    context = ToolPermissionContext(always_deny_rules={"userSettings": ["write"]})
    tool_call = ToolCall(id="1", name="write", arguments={})

    result = execute_tool_call(tool_call, registry, context, NoOpApprovalAdapter())

    assert result.is_error
    assert "blocked by permission rules" in result.content


def test_execute_tool_call_unknown_tool():
    registry = ToolRegistry([ReadTool()])
    context = ToolPermissionContext()
    tool_call = ToolCall(id="1", name="unknown_tool", arguments={})

    result = execute_tool_call(tool_call, registry, context, NoOpApprovalAdapter())

    assert result.is_error
    assert "Unknown tool" in result.content
