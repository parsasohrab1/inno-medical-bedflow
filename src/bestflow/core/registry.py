"""Small in-process registry for independently implemented domain modules."""
from typing import Any, Callable

class ModuleRegistry:
    def __init__(self):
        self._modules: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, handler: Callable[..., Any]) -> None:
        key = name.strip().lower()
        if not key or not callable(handler):
            raise ValueError("A non-empty module name and callable handler are required")
        if key in self._modules:
            raise ValueError(f"Module already registered: {key}")
        self._modules[key] = handler

    def run(self, name: str, **kwargs: Any) -> Any:
        key = name.strip().lower()
        if key not in self._modules:
            raise KeyError(f"Unknown module: {key}")
        return self._modules[key](**kwargs)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._modules))
