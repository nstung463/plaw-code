"""Abstract base class for all plaw-code tools.

A tool is anything the agent is allowed to call.  Subclasses only need to
override :meth:`name`, :meth:`description`, :meth:`parameters`, and
:meth:`run`.

Example
-------
>>> class SayHello(Tool):
...     name = "say_hello"
...     description = "Print a greeting."
...     parameters = {
...         "type": "object",
...         "properties": {
...             "name": {"type": "string", "description": "Person's name"},
...         },
...         "required": ["name"],
...     }
...     def run(self, name: str) -> str:
...         return f"Hello, {name}!"
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Tool(ABC):
    """Base class for all tools.

    Attributes
    ----------
    name:
        Unique snake_case identifier used by the model to call the tool.
    description:
        Short human-readable description sent to the model.
    parameters:
        JSON Schema object describing the tool's arguments.
    """

    #: Override in subclasses
    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {"type": "object", "properties": {}, "required": []}

    @abstractmethod
    def run(self, **kwargs: Any) -> str:
        """Execute the tool and return a plain-text result.

        The keyword arguments are the parsed JSON parameters from the model.
        Always return a string — the agent will forward it back to the model
        as a tool result message.
        """

    # ------------------------------------------------------------------
    # OpenAI function-calling schema helpers
    # ------------------------------------------------------------------

    def to_openai_schema(self) -> dict[str, Any]:
        """Return the OpenAI *function* tool definition for this tool."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def __repr__(self) -> str:  # pragma: no cover
        return f"{type(self).__name__}(name={self.name!r})"
