"""Reusable learning module registry supporting Level B extensibility."""

from __future__ import annotations

from app.contracts.module import LearningModule
from app.modules.binary_search.module import BinarySearchModule


class ModuleRegistry:
    """Central registry for learning modules with competition active-module lock."""

    def __init__(self, active_module_id: str = "binary_search") -> None:
        self._modules: dict[str, LearningModule] = {}
        self._active_module_id = active_module_id

    def register(self, module: LearningModule) -> None:
        card = module.get_concept_card()
        if card.module_id != module.module_id:
            raise ValueError(
                f"Module ID mismatch: {module.module_id} != {card.module_id}"
            )
        if not card.evaluation_checkpoints or not card.sections:
            raise ValueError(f"Module {module.module_id} missing required concept sections/checkpoints")
        self._modules[module.module_id] = module

    def get(self, module_id: str) -> LearningModule:
        if module_id not in self._modules:
            raise KeyError(f"Unknown learning module: {module_id}")
        return self._modules[module_id]

    def get_active(self) -> LearningModule:
        return self.get(self._active_module_id)

    def list_registered_ids(self) -> list[str]:
        return list(self._modules.keys())


def create_default_registry(active_module_id: str = "binary_search") -> ModuleRegistry:
    """Create the default registry with Binary Search as the active competition module."""
    registry = ModuleRegistry(active_module_id=active_module_id)
    registry.register(BinarySearchModule())
    return registry
