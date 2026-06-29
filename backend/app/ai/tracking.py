import functools
from typing import Any, Callable, TypeVar

from app.ai.providers import AIProviderFactory

F = TypeVar("F", bound=Callable[..., Any])


def observe(name: str = "") -> Callable[[F], F]:
    """Optional Langfuse observe decorator — no-op when Langfuse is unavailable."""

    def decorator(func: F) -> F:
        try:
            from langfuse.decorators import observe as langfuse_observe

            return langfuse_observe(name=name)(func)  # type: ignore
        except Exception:
            @functools.wraps(func)
            async def wrapper(*args: Any, **kwargs: Any) -> Any:
                return await func(*args, **kwargs)

            return wrapper  # type: ignore

    return decorator


class _NoOpContext:
    def update_current_observation(self, **kwargs: Any) -> None:
        pass


try:
    from langfuse.decorators import langfuse_context as _langfuse_context
except Exception:
    _langfuse_context = _NoOpContext()


langfuse_context = _langfuse_context


class LangfuseTracker:
    """Wrap AI calls with Langfuse observability when configured."""

    @staticmethod
    @observe(name="ai_completion")
    async def complete(prompt: str, system: str = "", provider: str | None = None, **kwargs: Any) -> str:
        ai = AIProviderFactory.create(provider)
        langfuse_context.update_current_observation(
            metadata={"provider": provider or "default", "prompt_length": len(prompt)}
        )
        return await ai.complete(prompt, system=system, **kwargs)

    @staticmethod
    @observe(name="ai_embedding")
    async def embed(text: str, provider: str | None = None) -> list[float]:
        ai = AIProviderFactory.create(provider)
        return await ai.embed(text)
