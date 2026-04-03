from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from permissions.models import (
    PermissionAllowDecision,
    PermissionAskDecision,
    PermissionBehavior,
    PermissionDenyDecision,
    PermissionDecision,
    PermissionMode,
    ToolPermissionContext,
)
from permissions.rule_parser import (
    normalize_legacy_tool_name,
    permission_rule_value_from_string,
    tool_rule_matches,
)

if TYPE_CHECKING:
    from tools.base import BaseTool

PROTECTED_PATTERNS = [
    r"\.git[\s/]",
    r"\.git$",
    r"\.claude[\s/]",
    r"\.claude$",
    r"\.ssh[\s/]",
    r"\.ssh$",
    r"\.aws[\s/]",
    r"\.aws$",
    r"\.config[\s/]",
    r"\.config$",
]


class PermissionPolicy:
    def has_permissions_to_use_tool(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        context: ToolPermissionContext,
    ) -> PermissionDecision:
        rule_decision = self.check_rule_based_permissions(tool, input_data, context)
        if rule_decision is not None:
            return rule_decision

        path_decision = self.check_path_safety(tool, input_data)
        if path_decision is not None:
            return path_decision

        if context.mode == PermissionMode.BYPASS_PERMISSIONS:
            return PermissionAllowDecision(decision_reason="bypassPermissionsMode")

        if context.mode == PermissionMode.ACCEPT_EDITS:
            accept_edits_result = self._check_accept_edits_mode(tool, context)
            if accept_edits_result is not None:
                return accept_edits_result

        always_allow = self.tool_always_allowed(tool, context)
        if always_allow:
            return PermissionAllowDecision(decision_reason="alwaysAllowRules")

        if context.mode == PermissionMode.DONT_ASK:
            return PermissionDenyDecision(
                message=f"{tool.name} denied in dontAsk mode",
                decision_reason="dontAskMode",
            )

        return PermissionAskDecision(
            message=f"Permission required to use {tool.name}",
        )

    def _check_accept_edits_mode(
        self,
        tool: BaseTool,
        context: ToolPermissionContext,
    ) -> PermissionDecision | None:
        if tool.mutates_state:
            workspace_root = context.additional_working_directories.get(
                "workspaceRoot", ""
            )
            always_allow = self.tool_always_allowed(tool, context)
            if always_allow:
                return PermissionAllowDecision(decision_reason="acceptEditsMode")
            return PermissionAskDecision(
                message=f"{tool.name} requires confirmation even in acceptEdits mode",
                decision_reason="acceptEditsWithAsk",
            )
        return None

    def check_rule_based_permissions(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
        context: ToolPermissionContext,
    ) -> PermissionDecision | None:
        deny_rules = self._get_rules_by_behavior(context, PermissionBehavior.DENY)
        for rule in deny_rules:
            match_result = self._tool_matches_rule(tool, rule, input_data)
            if match_result:
                return PermissionDenyDecision(
                    message=f"{tool.name} is blocked by permission rules",
                    decision_reason="alwaysDenyRules",
                )

        ask_rules = self._get_rules_by_behavior(context, PermissionBehavior.ASK)
        for rule in ask_rules:
            match_result = self._tool_matches_rule(tool, rule, input_data)
            if match_result:
                return PermissionAskDecision(
                    message=f"{tool.name} requires confirmation",
                    decision_reason="alwaysAskRules",
                )

        return None

    def check_path_safety(
        self,
        tool: BaseTool,
        input_data: dict[str, Any],
    ) -> PermissionDecision | None:
        if tool.name == "Bash":
            command = input_data.get("command", "")
            for pattern in PROTECTED_PATTERNS:
                if re.search(pattern, command):
                    return PermissionAskDecision(
                        message=f"Command accesses protected path matching {pattern}",
                        blocked_path=pattern,
                    )
        return None

    def tool_always_allowed(
        self,
        tool: BaseTool,
        context: ToolPermissionContext,
    ) -> bool:
        for source, rules in context.always_allow_rules.items():
            for rule in rules:
                rule_tool, _ = permission_rule_value_from_string(rule)
                if rule_tool == tool.name and "(" not in rule:
                    return True
        return False

    def get_deny_rule_for_tool(
        self,
        tool: BaseTool,
        context: ToolPermissionContext,
    ) -> str | None:
        for source, rules in context.always_deny_rules.items():
            for rule in rules:
                if self._tool_matches_rule(tool, rule, {}):
                    return rule
        return None

    def get_ask_rule_for_tool(
        self,
        tool: BaseTool,
        context: ToolPermissionContext,
    ) -> str | None:
        for source, rules in context.always_ask_rules.items():
            for rule in rules:
                if self._tool_matches_rule(tool, rule, {}):
                    return rule
        return None

    def _get_rules_by_behavior(
        self,
        context: ToolPermissionContext,
        behavior: PermissionBehavior,
    ) -> list[str]:
        if behavior == PermissionBehavior.DENY:
            rules_dict = context.always_deny_rules
        elif behavior == PermissionBehavior.ASK:
            rules_dict = context.always_ask_rules
        else:
            return []

        rules: list[str] = []
        for source_rules in rules_dict.values():
            rules.extend(source_rules)
        return rules

    def _tool_matches_rule(
        self,
        tool: BaseTool,
        rule: str,
        input_data: dict[str, Any],
    ) -> bool:
        matches, content_pattern = tool_rule_matches(tool.name, rule)
        if not matches:
            return self.tool_matches_mcp_rule(tool.name, rule)
        if not content_pattern:
            return True
        return self._rule_content_matches(tool.name, content_pattern, input_data)

    def _rule_content_matches(
        self,
        tool_name: str,
        content_pattern: str,
        input_data: dict[str, Any],
    ) -> bool:
        if content_pattern in {"", "*"}:
            return True

        if tool_name == "Bash":
            command = str(input_data.get("command", "")).strip()
            pattern = content_pattern.strip()
            if pattern.endswith(":*"):
                prefix = pattern[:-2].strip()
                return command.startswith(prefix)
            if pattern.endswith("*"):
                prefix = pattern[:-1].strip()
                return command.startswith(prefix)
            return command == pattern or pattern in command

        for value in input_data.values():
            if isinstance(value, str) and content_pattern in value:
                return True
        return False

    def tool_matches_mcp_rule(self, tool_name: str, rule: str) -> bool:
        if rule.startswith("mcp__"):
            rule_server = rule[5:].split("__")[0] if "__" in rule[5:] else rule[5:]
            if f"mcp__{rule_server}__" in tool_name:
                return True
            if rule.endswith("__*") and tool_name.startswith(
                f"mcp__{rule_server[:-3]}"
            ):
                return True
        return False
