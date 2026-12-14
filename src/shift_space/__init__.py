"""Korean and English proofreading without external services."""

from .checker import Checker

__all__ = ["Checker", "check"]


def check(text: str, **options) -> list[dict]:
    """Check one string. Reuse a Checker for multiple calls or document profiles."""
    checker = Checker(**options)
    return checker.find(text, vocabulary=checker.document_vocabulary(text.splitlines()))
