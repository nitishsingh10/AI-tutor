"""Reusable learning module registry supporting Level B full DSA catalog & custom topics."""

from __future__ import annotations

from app.contracts.module import LearningModule
from app.modules.binary_search.module import BinarySearchModule
from app.modules.dsa_catalog.modules import build_all_curated_dsa_modules


class ModuleRegistry:
    """Central registry for learning modules."""

    def __init__(self, active_module_id: str = "binary_search") -> None:
        self._modules: dict[str, LearningModule] = {}
        self._curated_ids: list[str] = []
        self._active_module_id = active_module_id

    def register(self, module: LearningModule, *, curated: bool = True) -> None:
        card = module.get_concept_card()
        if card.module_id != module.module_id:
            raise ValueError(
                f"Module ID mismatch: {module.module_id} != {card.module_id}"
            )
        if not card.evaluation_checkpoints or not card.sections:
            raise ValueError(
                f"Module {module.module_id} missing required concept sections/checkpoints"
            )
        self._modules[module.module_id] = module
        if curated and module.module_id not in self._curated_ids:
            self._curated_ids.append(module.module_id)

    def get(self, module_id: str) -> LearningModule:
        if module_id not in self._modules:
            raise KeyError(f"Unknown learning module: {module_id}")
        return self._modules[module_id]

    def get_active(self) -> LearningModule:
        return self.get(self._active_module_id)

    def list_registered_ids(self) -> list[str]:
        return list(self._modules.keys())

    def list_catalog(self) -> list[dict[str, str]]:
        """Return curated DSA catalog metadata for the product UI."""
        items: list[dict[str, str]] = []
        for mid in self._curated_ids:
            card = self._modules[mid].get_concept_card()
            items.append({
                "module_id": card.module_id,
                "title": card.title,
                "category": card.category,
                "difficulty": card.difficulty,
                "viz_type": card.viz_type,
                "complexity": card.complexity,
                "preview_snippet": card.preview_snippet,
                "learning_objective": card.learning_objective,
            })
        return items


def create_default_registry(active_module_id: str = "binary_search") -> ModuleRegistry:
    """Create the competition-locked registry with only Binary Search."""
    registry = ModuleRegistry(active_module_id=active_module_id)
    registry.register(BinarySearchModule())
    return registry


def create_full_dsa_registry(active_module_id: str = "binary_search") -> ModuleRegistry:
    """Create the full DSA product registry with Binary Search + all curated DSA modules."""
    registry = ModuleRegistry(active_module_id=active_module_id)
    registry.register(BinarySearchModule())
    for mod in build_all_curated_dsa_modules():
        registry.register(mod)
    return registry
