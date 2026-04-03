from __future__ import annotations

import re
from typing import Optional

LEGACY_TOOL_NAME_MAP: dict[str, str] = {
    "Task": "Agent",
    "Tasks": "Agents",
}


def escape_rule_content(content: str) -> str:
    return (
        content.replace("\\(", "\0(")
        .replace("\\)", "\0)")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("\0", "\\")
    )


def unescape_rule_content(content: str) -> str:
    result = ""
    i = 0
    while i < len(content):
        if content[i] == "\\" and i + 1 < len(content) and content[i + 1] in "()":
            result += content[i + 1]
            i += 2
        else:
            result += content[i]
            i += 1
    return result


def find_first_unescaped_char(s: str, char: str) -> int:
    paren_depth = 0
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in "()":
            i += 2
            continue
        if s[i] == char and paren_depth == 0:
            return i
        if s[i] == "(":
            paren_depth += 1
        elif s[i] == ")":
            paren_depth -= 1
        i += 1
    return -1


def find_last_unescaped_char(s: str, char: str) -> int:
    paren_depth = 0
    i = len(s) - 1
    while i >= 0:
        if s[i] == "\\" and i > 0 and s[i - 1] in "()":
            i -= 2
            continue
        if s[i] == char and paren_depth == 0:
            return i
        if s[i] == ")":
            paren_depth += 1
        elif s[i] == "(":
            paren_depth -= 1
        i -= 1
    return -1


def normalize_legacy_tool_name(name: str) -> str:
    return LEGACY_TOOL_NAME_MAP.get(name, name)


def permission_rule_value_from_string(rule: str) -> tuple[str, Optional[str]]:
    paren_idx = find_first_unescaped_char(rule, "(")
    if paren_idx == -1:
        return normalize_legacy_tool_name(rule.strip()), None
    tool_name = rule[:paren_idx].strip()
    close_idx = find_last_unescaped_char(rule, ")")
    if close_idx == -1:
        return normalize_legacy_tool_name(tool_name), None
    content = rule[paren_idx + 1 : close_idx]
    return normalize_legacy_tool_name(tool_name), unescape_rule_content(content)


def permission_rule_value_to_string(
    tool_name: str, content: Optional[str] = None
) -> str:
    if content is None:
        return tool_name
    return f"{tool_name}({escape_rule_content(content)})"


TOOL_RULE_PATTERN = re.compile(r"^([^(]+)(?:\((.+)\))?$")


def tool_rule_matches(tool_name: str, rule: str) -> tuple[bool, Optional[str]]:
    match = TOOL_RULE_PATTERN.match(rule.strip())
    if not match:
        return (False, None)
    rule_tool = normalize_legacy_tool_name(match.group(1).strip())
    if rule_tool != tool_name:
        return (False, None)
    content_pattern = match.group(2)
    if content_pattern:
        return (True, unescape_rule_content(content_pattern))
    return (True, None)
