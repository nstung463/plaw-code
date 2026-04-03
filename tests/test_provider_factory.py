from __future__ import annotations

from providers.provider import (
    AzureOpenAIProvider,
    EchoProvider,
    GeminiProvider,
    OllamaProvider,
    OpenAIProvider,
    OpenRouterProvider,
    create_default_provider,
)


def test_provider_factory_defaults_to_echo(monkeypatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_DEPLOYMENT", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)

    provider = create_default_provider("test-model")

    assert isinstance(provider, EchoProvider)


def test_provider_factory_selects_azure(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "azure")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "azure-deployment")

    provider = create_default_provider("azure-deployment")

    assert isinstance(provider, AzureOpenAIProvider)
    assert provider.model_name == "azure-deployment"


def test_provider_factory_selects_openai(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    provider = create_default_provider("gpt-test")

    assert isinstance(provider, OpenAIProvider)
    assert provider.model_name == "gpt-test"


def test_provider_factory_selects_gemini(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    provider = create_default_provider("gemini-test")

    assert isinstance(provider, GeminiProvider)
    assert provider.model_name == "gemini-test"


def test_provider_factory_selects_openrouter(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    provider = create_default_provider("router-test")

    assert isinstance(provider, OpenRouterProvider)
    assert provider.model_name == "router-test"


def test_provider_factory_selects_ollama(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "ollama")

    provider = create_default_provider("llama3.1")

    assert isinstance(provider, OllamaProvider)
    assert provider.model_name == "llama3.1"


def test_provider_factory_falls_back_to_echo_for_unknown_provider(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "unknown")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_DEPLOYMENT", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)

    provider = create_default_provider("ignored")

    assert isinstance(provider, EchoProvider)
