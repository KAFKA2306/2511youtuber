from typing import Any, Iterable, Protocol, Sequence


def has_credentials(provider: object) -> bool:
    return bool(getattr(provider, "api_keys", ()))


class Provider(Protocol):
    name: str

    def is_available(self) -> bool: ...

    def execute(self, **kwargs: Any) -> Any: ...


class AllProvidersFailedError(RuntimeError):
    def __init__(
        self,
        providers: Sequence[str],
        errors: dict[str, Exception],
        unavailable: Sequence[str] = (),
    ):
        unavailable_names = set(unavailable)
        details = []
        for provider in providers:
            if provider in errors:
                detail = _safe_exception_summary(errors[provider])
            elif provider in unavailable_names:
                detail = "unavailable"
            else:
                continue
            details.append(f"{provider} ({detail})")
        message = ", ".join(details) or "no providers"
        super().__init__(f"All providers failed: {message}")
        self.providers = providers
        self.errors = errors
        self.unavailable = tuple(unavailable)


def _safe_exception_summary(exc: Exception) -> str:
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    if status is None:
        status = getattr(exc, "status_code", None)
    if type(status) is int and 100 <= status <= 599:
        return f"{type(exc).__name__} (HTTP {status})"
    return f"{type(exc).__name__} (HTTP status unavailable)"


class ProviderChain:
    def __init__(self, providers: Iterable[Provider]):
        self.providers = sorted(
            providers,
            key=lambda provider: getattr(provider, "priority", 0),
            reverse=True,
        )

    def execute(self, **kwargs: Any) -> Any:
        errors: dict[str, Exception] = {}
        unavailable = []
        for provider in self.providers:
            if not provider.is_available():
                unavailable.append(provider.name)
                continue
            try:
                return provider.execute(**kwargs)
            except Exception as exc:  # noqa: BLE001 - bubble up aggregated failure
                errors[provider.name] = exc
        raise AllProvidersFailedError(
            [p.name for p in self.providers], errors, unavailable
        )


def execute_with_fallback(providers: Iterable[Provider], **kwargs: Any) -> Any:
    return ProviderChain(providers).execute(**kwargs)
