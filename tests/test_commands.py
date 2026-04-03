import pytest

from commands.factory import create_default_registry
from commands.models import Command
from commands.registry import CommandRegistry
from commands.router import CommandRouter


def test_command_registry_register_and_get():
    registry = CommandRegistry()
    cmd = Command(name="test", description="Test command")
    registry.register(cmd)

    assert registry.get("test") is cmd
    assert registry.get("TEST") is None


def test_command_registry_aliases():
    registry = CommandRegistry()
    cmd = Command(
        name="permissions", description="Manage permissions", aliases=["perm"]
    )
    registry.register(cmd)

    assert registry.get("permissions") is cmd
    assert registry.get("perm") is cmd


def test_command_registry_list_all():
    registry = CommandRegistry()
    registry.register(Command(name="b", description="B"))
    registry.register(Command(name="a", description="A"))

    commands = registry.list_all()

    assert len(commands) == 2
    assert [c.name for c in commands] == ["a", "b"]


def test_command_registry_get_visible():
    registry = CommandRegistry()
    registry.register(Command(name="visible", description="Visible", is_hidden=False))
    registry.register(Command(name="hidden", description="Hidden", is_hidden=True))

    visible = registry.get_visible()

    assert len(visible) == 1
    assert visible[0].name == "visible"


def test_create_default_registry_has_tier1_commands():
    registry = create_default_registry()

    assert registry.get("help") is not None
    assert registry.get("doctor") is not None
    assert registry.get("resume") is not None
    assert registry.get("permissions") is not None
    assert registry.get("model") is not None
    assert registry.get("config") is not None


def test_command_router_parse():
    registry = CommandRegistry()
    cmd = Command(name="help", description="Help")
    registry.register(cmd)
    router = CommandRouter(registry)

    result = router.parse("/help")

    assert result is not None
    assert result[0] == "help"
    assert result[1] == ""


def test_command_router_parse_with_args():
    registry = CommandRegistry()
    cmd = Command(name="model", description="Model")
    registry.register(cmd)
    router = CommandRouter(registry)

    result = router.parse("/model claude-opus-4")

    assert result is not None
    assert result[0] == "model"
    assert result[1] == "claude-opus-4"


def test_command_router_parse_non_command():
    registry = CommandRegistry()
    router = CommandRouter(registry)

    result = router.parse("hello world")

    assert result is None


def test_command_router_is_command():
    registry = CommandRegistry()
    router = CommandRouter(registry)

    assert router.is_command("/help") is True
    assert router.is_command("hello") is False


def test_command_router_route():
    registry = CommandRegistry()
    result_holder = {}

    def handler(args: str, ctx: dict, on_done):
        result_holder["args"] = args

    cmd = Command(name="test", description="Test", handler=handler)
    registry.register(cmd)
    router = CommandRouter(registry)

    success = router.route("/test arg", {}, lambda x: None)

    assert success is True
    assert result_holder.get("args") == "arg"


def test_command_router_route_non_command():
    registry = CommandRegistry()
    router = CommandRouter(registry)

    success = router.route("hello", {}, lambda x: None)

    assert success is False
