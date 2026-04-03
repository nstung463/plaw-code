from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic  # type: ignore[import-not-found]
from langchain_google_genai import ChatGoogleGenerativeAI  # type: ignore[import-not-found]
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import AzureChatOpenAI  # type: ignore[import-not-found]
from langchain_openai import ChatOpenAI  # type: ignore[import-not-found]

from providers.base import Provider


def _env(name: str, default: str | None = None) -> str | None:
    return os.getenv(name, default)


class EchoProvider(Provider):
    def get_chat_model(self) -> BaseChatModel:
        class _EchoChatModel(BaseChatModel):
            def bind_tools(
                self,
                tools: list[dict[str, object] | type | object],
                *,
                tool_choice: str | None = None,
                **kwargs: object,
            ):
                return self

            def _generate(  # type: ignore[override]
                self,
                messages: list[object],
                stop: list[str] | None = None,
                run_manager: object | None = None,
                **kwargs: object,
            ):
                from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
                from langchain_core.outputs import ChatGeneration, ChatResult

                prompt = ""
                for message in reversed(messages):
                    if isinstance(message, HumanMessage):
                        prompt = str(message.content)
                        break
                response = AIMessage(content=f"[echo] {prompt}")
                return ChatResult(generations=[ChatGeneration(message=response)])

            @property
            def _llm_type(self) -> str:
                return "echo-chat-model"

        return _EchoChatModel()


class AnthropicProvider(Provider):
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or str(_env("ANTHROPIC_MODEL", "claude-sonnet-4"))

    def get_chat_model(self) -> BaseChatModel:
        return ChatAnthropic(model=self.model_name)


class OpenAIProvider(Provider):
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or str(_env("OPENAI_MODEL", "gpt-4.1"))

    def get_chat_model(self) -> BaseChatModel:
        return ChatOpenAI(model=self.model_name)


class GeminiProvider(Provider):
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or str(_env("GEMINI_MODEL", "gemini-2.5-pro"))

    def get_chat_model(self) -> BaseChatModel:
        return ChatGoogleGenerativeAI(model=self.model_name)


class OpenRouterProvider(Provider):
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or str(_env("OPENROUTER_MODEL", "openai/gpt-4.1"))

    def get_chat_model(self) -> BaseChatModel:
        return ChatOpenAI(
            model=self.model_name,
            base_url=str(_env("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")),
            api_key=os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY"),
        )


class OllamaProvider(Provider):
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or str(_env("OLLAMA_MODEL", "llama3.1"))

    def get_chat_model(self) -> BaseChatModel:
        return ChatOpenAI(
            model=self.model_name,
            base_url=str(_env("OLLAMA_BASE_URL", "http://localhost:11434/v1")),
            api_key=os.getenv("OLLAMA_API_KEY", "ollama"),
        )


class AzureOpenAIProvider(Provider):
    def __init__(
        self,
        model_name: str | None = None,
        deployment_name: str | None = None,
        endpoint: str | None = None,
        api_version: str | None = None,
    ) -> None:
        self.model_name = model_name or str(_env("AZURE_OPENAI_MODEL", "gpt-4.1"))
        self.deployment_name = deployment_name or _env("AZURE_OPENAI_DEPLOYMENT")
        self.endpoint = endpoint or _env("AZURE_OPENAI_ENDPOINT")
        self.api_version = api_version or str(_env("AZURE_OPENAI_API_VERSION", "2024-10-21"))

    def get_chat_model(self) -> BaseChatModel:
        return AzureChatOpenAI(
            model=self.model_name,
            azure_deployment=self.deployment_name,
            azure_endpoint=self.endpoint,
            api_version=self.api_version,
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        )


def create_default_provider(model_name: str | None = None) -> Provider:
    provider_name = os.getenv("LLM_PROVIDER", "anthropic").strip().lower()
    has_azure_config = all(
        [
            os.getenv("AZURE_OPENAI_API_KEY"),
            os.getenv("AZURE_OPENAI_ENDPOINT"),
            os.getenv("AZURE_OPENAI_DEPLOYMENT"),
        ]
    )

    if provider_name == "azure":
        if has_azure_config:
            return AzureOpenAIProvider(model_name=model_name)
        return EchoProvider()
    if provider_name == "openai":
        if os.getenv("OPENAI_API_KEY"):
            return OpenAIProvider(model_name=model_name)
        return EchoProvider()
    if provider_name == "gemini":
        if os.getenv("GEMINI_API_KEY"):
            return GeminiProvider(model_name=model_name)
        return EchoProvider()
    if provider_name == "openrouter":
        if os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY"):
            return OpenRouterProvider(model_name=model_name)
        return EchoProvider()
    if provider_name == "ollama":
        return OllamaProvider(model_name=model_name)
    if provider_name == "anthropic":
        if os.getenv("ANTHROPIC_API_KEY"):
            return AnthropicProvider(model_name=model_name)
        return EchoProvider()

    if os.getenv("ANTHROPIC_API_KEY"):
        return AnthropicProvider(model_name=model_name)
    if has_azure_config:
        return AzureOpenAIProvider(model_name=model_name)
    if os.getenv("OPENAI_API_KEY"):
        return OpenAIProvider(model_name=model_name)
    if os.getenv("GEMINI_API_KEY"):
        return GeminiProvider(model_name=model_name)
    if os.getenv("OPENROUTER_API_KEY"):
        return OpenRouterProvider(model_name=model_name)
    if os.getenv("OLLAMA_BASE_URL"):
        return OllamaProvider(model_name=model_name)

    return EchoProvider()
