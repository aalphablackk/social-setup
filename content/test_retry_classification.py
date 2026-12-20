import requests
from django.test import SimpleTestCase
from content.tasks import _retryable


class RetryClassificationTests(SimpleTestCase):
    def test_implicit_exception_context(self):
        try:
            try:
                response = requests.Response()
                response.status_code = 503
                raise requests.HTTPError(response=response)
            except requests.HTTPError:
                raise RuntimeError("Provider unavailable")
        except RuntimeError as exc:
            self.assertTrue(_retryable(exc))

    def test_cyclic_exception_chain_is_bounded(self):
        exc = ValueError("Invalid request")
        exc.__cause__ = exc
        self.assertFalse(_retryable(exc))

    def test_suppressed_context_is_not_retried(self):
        try:
            try:
                raise TimeoutError()
            except TimeoutError:
                raise ValueError("Invalid request") from None
        except ValueError as exc:
            self.assertFalse(_retryable(exc))
