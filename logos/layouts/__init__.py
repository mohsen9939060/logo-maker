"""Layout registry. Each layout turns a Context into a Scene.

A layout is registered with the ``@layout`` decorator and its constraints:
``min_words`` / ``max_chars`` for the name, and ``mono`` if it needs the
monogram letter.
"""
from dataclasses import dataclass

REGISTRY = {}


@dataclass(frozen=True)
class LayoutInfo:
    """A registered layout and its constraints."""

    key: str
    func: callable
    min_words: int = 1
    max_chars: int = 99
    needs_symbol: bool = False
    weights: tuple = (400, 500, 600, 700, 800)


def layout(key, **constraints):
    """Decorator that registers a layout function."""
    def register(func):
        REGISTRY[key] = LayoutInfo(key, func, **constraints)
        return func
    return register


def _load():
    """Import the layout modules so their decorators run."""
    from logos.layouts import basic, lockups, shapes, symbols  # noqa: F401


_load()
