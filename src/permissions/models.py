from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class PermissionMode(str, Enum):
    DEFAULT = "default"
    ACCEPT_EDITS = "acceptEdits"
    BYPASS_PERMISSIONS = "bypassPermissions"
    DONT_ASK = "dontAsk"
    PLAN = "plan"
    AUTO = "auto"
    BUBBLE = "bubble"


class PermissionBehavior(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    ASK = "ask"
    PASSTHROUGH = "passthrough"


class PermissionRuleSource(str, Enum):
    USER_SETTINGS = "userSettings"
    PROJECT_SETTINGS = "projectSettings"
    LOCAL_SETTINGS = "localSettings"
    FLAG_SETTINGS = "flagSettings"
    POLICY_SETTINGS = "policySettings"
    CLI_ARG = "cliArg"
    COMMAND = "command"
    SESSION = "session"


class PermissionRuleValue(BaseModel):
    tool_name: str
    rule_content: Optional[str] = None


class PermissionRule(BaseModel):
    source: PermissionRuleSource
    rule_behavior: PermissionBehavior
    rule_value: PermissionRuleValue


class PermissionDecision(BaseModel):
    behavior: PermissionBehavior
    message: Optional[str] = None
    updated_input: Optional[dict[str, Any]] = None
    user_modified: bool = False
    tool_use_id: Optional[str] = None


class PermissionAllowDecision(PermissionDecision):
    behavior: PermissionBehavior = PermissionBehavior.ALLOW
    decision_reason: Optional[str] = None
    accept_feedback: Optional[str] = None
    content_blocks: Optional[list[Any]] = None


class PermissionDenyDecision(PermissionDecision):
    behavior: PermissionBehavior = PermissionBehavior.DENY
    decision_reason: Optional[str] = None


class PermissionAskDecision(PermissionDecision):
    behavior: PermissionBehavior = PermissionBehavior.ASK
    suggestions: Optional[list[dict[str, Any]]] = None
    decision_reason: Optional[str] = None
    blocked_path: Optional[str] = None
    is_bash_security_check_for_misparsing: bool = False
    pending_classifier_check: Optional[dict[str, Any]] = None
    content_blocks: Optional[list[Any]] = None


class PermissionPassthroughDecision(PermissionDecision):
    behavior: PermissionBehavior = PermissionBehavior.PASSTHROUGH
    updated_input: Optional[dict[str, Any]] = None


class ToolPermissionContext(BaseModel):
    mode: PermissionMode = PermissionMode.DEFAULT
    additional_working_directories: dict[str, Any] = Field(default_factory=dict)
    always_allow_rules: dict[str, list[str]] = Field(default_factory=dict)
    always_deny_rules: dict[str, list[str]] = Field(default_factory=dict)
    always_ask_rules: dict[str, list[str]] = Field(default_factory=dict)
    is_bypass_permissions_mode_available: bool = False
    is_auto_mode_available: bool = False
    should_avoid_permission_prompts: bool = False
    pre_plan_mode: Optional[PermissionMode] = None
    stripped_dangerous_rules: Optional[dict[str, list[str]]] = None
