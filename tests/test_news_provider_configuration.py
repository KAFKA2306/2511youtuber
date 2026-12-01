import unittest
from types import SimpleNamespace

from src.providers.base import AllProvidersFailedError, ProviderChain
from src.providers.news_assembly import build_news_providers


class NewsProviderConfigurationTests(unittest.TestCase):
    def test_disabled_perplexity_is_not_added_to_news_provider_chain(self):
        calls = []
        gemini_provider = object()

        def build_perplexity(**kwargs):
            calls.append(("perplexity", kwargs))
            return object()

        def build_gemini(**kwargs):
            calls.append(("gemini", kwargs))
            return gemini_provider

        config = SimpleNamespace(
            perplexity=SimpleNamespace(enabled=False)
        )
        providers = build_news_providers(
            config,
            "gemini-test-model",
            perplexity_provider=build_perplexity,
            gemini_provider=build_gemini,
        )

        self.assertEqual(providers, [gemini_provider])
        self.assertEqual(calls, [("gemini", {"model": "gemini-test-model"})])

    def test_enabled_perplexity_keeps_its_configured_options(self):
        calls = []

        def build_perplexity(**kwargs):
            calls.append(("perplexity", kwargs))
            return "perplexity-provider"

        def build_gemini(**kwargs):
            calls.append(("gemini", kwargs))
            return "gemini-provider"

        config = SimpleNamespace(
            perplexity=SimpleNamespace(
                enabled=True,
                model="sonar-pro",
                temperature=0.4,
                max_tokens=1024,
                search_recency_filter="day",
            )
        )
        providers = build_news_providers(
            config,
            "gemini-test-model",
            perplexity_provider=build_perplexity,
            gemini_provider=build_gemini,
        )

        self.assertEqual(providers, ["perplexity-provider", "gemini-provider"])
        self.assertEqual(
            calls,
            [
                (
                    "perplexity",
                    {
                        "model": "sonar-pro",
                        "temperature": 0.4,
                        "max_tokens": 1024,
                        "search_recency_filter": "day",
                    },
                ),
                ("gemini", {"model": "gemini-test-model"}),
            ],
        )

    def test_provider_failure_reports_safe_type_status_and_unavailable_only(self):
        class ProviderHTTPError(Exception):
            def __init__(self):
                super().__init__("sensitive response and credential content")
                self.response = SimpleNamespace(
                    status_code=503,
                    text="sensitive response body",
                )

        http_error = ProviderHTTPError()

        class FailingProvider:
            name = "perplexity"

            def is_available(self):
                return True

            def execute(self, **kwargs):
                raise http_error

        class UnavailableProvider:
            name = "gemini"

            def is_available(self):
                return False

            def execute(self, **kwargs):
                raise AssertionError("unavailable providers must not execute")

        with self.assertRaises(AllProvidersFailedError) as raised:
            ProviderChain([FailingProvider(), UnavailableProvider()]).execute()

        message = str(raised.exception)
        self.assertIn("ProviderHTTPError", message)
        self.assertIn("HTTP 503", message)
        self.assertIn("gemini (unavailable)", message)
        self.assertNotIn("sensitive", message)
        self.assertNotIn("credential", message)
        self.assertIs(raised.exception.errors["perplexity"], http_error)

    def test_provider_failure_without_http_status_never_includes_exception_text(self):
        class FailingProvider:
            name = "gemini"

            def is_available(self):
                return True

            def execute(self, **kwargs):
                raise RuntimeError("sensitive response body")

        with self.assertRaises(AllProvidersFailedError) as raised:
            ProviderChain([FailingProvider()]).execute()

        message = str(raised.exception)
        self.assertIn("RuntimeError (HTTP status unavailable)", message)
        self.assertNotIn("sensitive", message)


if __name__ == "__main__":
    unittest.main()
