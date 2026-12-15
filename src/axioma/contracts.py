from functools import wraps
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

def ensures(condition: str) -> Callable[[F], F]:
    """Formal postcondition decorator verified statically by Axioma's Z3 engine."""
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return func(*args, **kwargs)
        wrapper.__axioma_ensures__ = condition  # type: ignore[attr-defined]
        return wrapper  # type: ignore[return-value]
    return decorator
