"""
The model registry discovers all classes of Flync that inherit the
FlyncBaseModel.
The registry can be used as an import:
'from flync.core.utils.model_registry import MODEL_REGISTRY'

MODEL_REGISTRY -> Dict[str, Type[FlyncBaseModel]]
UNIQUE_REGISTRY -> Dict[str, Type[UniqueName]]

"""

import importlib
import inspect
import os
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Set, Type

from rich import print as rprint

from flync.model.flync_model import FlyncBaseModel
from flync.core.base_models import UniqueName


def _get_modules(base_path: str):
    base_path = Path(base_path).resolve()
    module_names = []

    for py_file in base_path.rglob("*.py"):
        if py_file.name == "__init__.py":
            continue
        rel_path = py_file.relative_to(base_path).with_suffix("")
        module_name = ".".join(rel_path.parts)
        module_names.append(module_name)

    return module_names


def _collect_models_by_parentclass(
    pymodule: ModuleType, parent_classes: List[Type]
) -> Dict[Type, Dict[str, Type]]:
    """Get all subclasses of a multiple parent classes from a python module.

    Args:
        pymodule (ModuleType): Python Module
        parent_classes (List[Type]):
            List of parent classes to build registries for.

    Returns:
        Dict[Type, Dict[str, Type]]:
            Dictionary of parent class to registry of subclasses.
    """

    _registries: Dict[Type, List[Type]] = {
        pc: [] for pc in parent_classes
    }  # Init an entry for each parentclass in the registries dict
    seen: Dict[Type, Set[str]] = {
        pc: set() for pc in parent_classes
    }  # seen dict to avoid duplicates

    def collect(model: Type, parent_class: Type):
        name = model.__name__
        # skip if already seen
        if name in seen[parent_class]:
            return
        seen[parent_class].add(name)
        _registries[parent_class].append(model)

        # Recurse, if any field is also a subclass
        if hasattr(model, "model_fields"):
            for field in model.model_fields.values():
                annotation = field.annotation
                if inspect.isclass(annotation) and issubclass(
                    annotation, parent_class
                ):
                    collect(annotation, parent_class)

    # go trough all members (classes, functions, etc.) of the module
    for _, obj in inspect.getmembers(pymodule, inspect.isclass):
        for parent_class in parent_classes:
            if issubclass(obj, parent_class) and obj is not parent_class:
                collect(obj, parent_class)

    return _registries


def _discover_flync_models(
    package_name: str = "flync",
) -> Dict[str, Type[FlyncBaseModel]]:
    """Method to discover all available Flync Models.

    Returns:
        Dict [ str, Type [FlyncBaseModel] ]:
            Dictionary of Names andFLYNC-Models (FLYNC Model Registry)
    """
    package_name = package_name
    package_path = os.path.abspath(
        os.path.join("src", package_name)
    )  # path to flync model directory
    parent_classes = [FlyncBaseModel, UniqueName]
    registries: Dict[Type, List[Type]] = {pc: [] for pc in parent_classes}

    for module in _get_modules(package_path):
        module_name = f"{package_name}.{module}"

        try:
            module_name = importlib.import_module(module_name)
            update = _collect_models_by_parentclass(
                pymodule=module_name, parent_classes=parent_classes
            )
            for c in parent_classes:
                if update[c]:
                    registries[c] = registries[c] + list(
                        set(update[c]) - set(registries[c])
                    )  # append without duplicates
        except Exception as e:
            print(f"Failed to import {module_name}: {e}")

    def _sort_by_module(e):
        return e.__module__

    for c in parent_classes:
        registries[c].sort(key=_sort_by_module)

    return registries


MODEL_REGISTRY = _discover_flync_models()[FlyncBaseModel]
UNIQUE_REGISTRY = _discover_flync_models()[
    UniqueName
]  # TODO: improve unique registry to be part of model registry

if __name__ == "__main__":
    rprint(MODEL_REGISTRY)
    rprint(UNIQUE_REGISTRY)
