from __future__ import annotations

from commands.registry import CommandRegistry

from commands.clear_command import COMMAND as clear_command
from commands.config import COMMAND as config_command
from commands.context_command import COMMAND as context_command
from commands.cost_command import COMMAND as cost_command
from commands.doctor import COMMAND as doctor_command
from commands.export_command import COMMAND as export_command
from commands.help import COMMAND as help_command
from commands.mcp_command import COMMAND as mcp_command
from commands.model import COMMAND as model_command
from commands.permissions import COMMAND as permissions_command
from commands.resume import COMMAND as resume_command
from commands.session_command import COMMAND as session_command
from commands.summary_command import COMMAND as summary_command


def create_default_registry() -> CommandRegistry:
    registry = CommandRegistry()
    registry.register(clear_command)
    registry.register(config_command)
    registry.register(context_command)
    registry.register(cost_command)
    registry.register(doctor_command)
    registry.register(export_command)
    registry.register(help_command)
    registry.register(mcp_command)
    registry.register(model_command)
    registry.register(permissions_command)
    registry.register(resume_command)
    registry.register(session_command)
    registry.register(summary_command)
    return registry
