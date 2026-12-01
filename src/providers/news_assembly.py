from __future__ import annotations

from typing import Any, Callable

from src.providers.base import Provider


def build_news_providers(
    config: Any,
    gemini_model: str,
    *,
    perplexity_provider: Callable[..., Provider],
    gemini_provider: Callable[..., Provider],
) -> list[Provider]:
    providers: list[Provider] = []
    perplexity_config = getattr(config, "perplexity", None) if config else None
    if perplexity_config and perplexity_config.enabled:
        providers.append(
            perplexity_provider(
                model=perplexity_config.model,
                temperature=perplexity_config.temperature,
                max_tokens=perplexity_config.max_tokens,
                search_recency_filter=perplexity_config.search_recency_filter,
            )
        )
    providers.append(gemini_provider(model=gemini_model))
    return providers
