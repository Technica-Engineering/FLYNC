"""
Generates FLYNC model skeletons for the SDK.

Builds example objects via polyfactory based factories - :class:`FLYNCFactory` for FLYNC model nodes,
:class:`ExternalConnectionFactory` for external connections and :class:`BASET1Factory` for BASE-T1 PHYs.
:func:`generate_node` and :func:`generate_external_node` create new objects inside a workspace and
:func:`dump_flync_workspace` writes a workspace back out.
"""

import pathlib
from os import curdir, sep
from pathlib import Path
from typing import Any, Optional, get_args

from pydantic import BaseModel, RootModel

from flync.model.flync_4_variability.resolution import FEATURE_MODEL_DOCUMENT
from flync.model.flync_model import FLYNCBaseModel, FLYNCModel
from flync.sdk.context.workspace_config import WorkspaceConfiguration
from flync.sdk.utils.field_utils import get_field_name_from_alias
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace, VariantWorkspaceWriteError
from flync.sdk.workspace.ids import ObjectId
from flync.sdk.workspace.objects import SemanticObject

from .factories import Factory, FLYNCFactory, safe_issubclass
from .nodes_helpers import available_flync_nodes, type_from_input


def __get_valid_path(paths: list[str]) -> list[str]:
    """
    Validate and extract a meaningful path from a list of string segments.

    Args:
        paths (list[str]): A list of path-like strings.

    Returns:
        list[str]: A list of non-numeric chunks representing a valid path, or an empty list if no valid path is found.
    """
    if len(paths) == 1 and paths[0] in ["", "."] or not paths:
        return []
    chunks_list = [p.split(".") for p in paths if p]
    for chunks in chunks_list:
        if all(not chunk.isdigit() for chunk in chunks):
            return chunks
    return chunks_list[0]


def dump_flync_workspace(
    flync_model: FLYNCModel,
    output_path: str | pathlib.Path,
    workspace_name: str | None,
    workspace_config: WorkspaceConfiguration | None = None,
) -> None:
    """
    Generate a FLYNC workspace from a FLYNCModel object.

    Args:
        flync_model (:class:`~flync.model.flync_model.FLYNCModel`): The FLYNC model to generate the workspace from.
        output_path (str | pathlib.Path): The path where the workspace will be created.
        workspace_name (str | None): Optional name for the workspace.
        workspace_config (WorkspaceConfiguration | None): Optional workspace configuration. Uses defaults if ``None``.

    Returns:
        None
    """

    ws = FLYNCWorkspace.load_model(
        flync_model,
        workspace_name,
        output_path,
        workspace_config=workspace_config,
    )
    ws.generate_configs()


def export_variant(
    flync_model: FLYNCModel,
    output_path: str | pathlib.Path,
    workspace_name: str | None = None,
    workspace_config: WorkspaceConfiguration | None = None,
) -> None:
    """
    Write one resolved product variant as a plain workspace, without variability.

    The output is an ordinary FLYNC workspace (no ``variability/`` folder, no variation points) that every FLYNC tool and
    converter can consume, e.g. to hand one vehicle configuration to a code generator.

    Args:
        flync_model (:class:`~flync.model.flync_model.FLYNCModel`): A model resolved for a variant, e.g.
        ``FLYNCWorkspace.load_workspace(name, path, variant="suv_eu").flync_model``.
        output_path (str | pathlib.Path): Folder to write the workspace to. It must not be the 150 % workspace itself.
        workspace_name (str | None): Optional name for the generated workspace.
        workspace_config (WorkspaceConfiguration | None): Optional workspace configuration. Uses defaults if ``None``.

    Raises:
        VariantWorkspaceWriteError: If ``output_path`` holds a variant workspace.
    """

    plain = flync_model.model_copy(update={"variability": None})
    if (pathlib.Path(output_path) / FEATURE_MODEL_DOCUMENT).exists():
        raise VariantWorkspaceWriteError(f"'{output_path}' holds a variant workspace; export the variant to another folder.")
    plain._active_variant = None
    dump_flync_workspace(plain, output_path, workspace_name or "exported_variant", workspace_config)


def generate_external_node(
    node: str | type[FLYNCBaseModel],
    node_path: Path | str,
    workspace_config: WorkspaceConfiguration | None = None,
    **override_values,
):
    """
    Generate external node.
    """

    node = type_from_input(node)
    # generate object from type
    model_factory = Factory.get_factory(node)
    flync_obj = model_factory.build(
        **override_values,
    )
    # dump to output
    if not isinstance(node_path, Path):
        node_path = Path(node_path)
    FLYNCWorkspace.load_model(flync_obj, file_path=node_path, workspace_config=workspace_config).generate_configs()


def _get_flync_path(model: BaseModel | list | set, field_name: str) -> str:
    """Determine the flync path based on model type."""
    if isinstance(model, (list, set)):
        return f"{field_name}.[]"
    if isinstance(model, FLYNCBaseModel) and field_name in type(model).model_fields:
        return f"{field_name}"
    return ""


def __resolve_semantic_object(
    so: SemanticObject,
    field_name: str,
) -> tuple[str, type[FLYNCBaseModel] | None]:
    """
    Resolve the FLYNC path and root type from a semantic object for a given field.

    Args:
        so (SemanticObject): The semantic object containing the model.
        field_name (str): The name of the field to resolve.

    Returns:
        tuple[str, type[FLYNCBaseModel] | None]:
            - `str`: The resolved FLYNC path for the field (e.g. ``"ethernet_ports.[]"`` for a list field).
            - `type[FLYNCBaseModel] | None`: The model type if the resolved value is a FLYNC model, ``None`` otherwise.
    """

    model = so.model
    if isinstance(model, dict) and field_name in model:
        model = model[field_name]
    root = type(model) if isinstance(model, FLYNCBaseModel) else None
    flync_path = _get_flync_path(model, field_name)
    return flync_path, root


def __resolve_path(valid_path: list[str], ws: FLYNCWorkspace) -> tuple[type[FLYNCBaseModel], str, str, FLYNCBaseModel | None]:
    """
    Walk ``valid_path`` segments and resolve the root type, the last field name, the FLYNC path, and the owner model.

    Args:
        valid_path (list[str]): A list of path segments (e.g. ``["ecus", "0", "ethernet_ports", "override_port"]``).
        ws (FLYNCWorkspace): The workspace to resolve against.

    Returns:
        tuple[type[FLYNCBaseModel], str, str, FLYNCBaseModel | None]:
            - ``type[FLYNCBaseModel]``: The resolved root model type (defaults to :class:`FLYNCModel`).
            - ``str``: The last resolved field name (e.g. ``"ethernet_ports"``).
            - ``str``: The FLYNC path for the field (e.g. ``"ethernet_ports.[]"``).
            - ``FLYNCBaseModel | None``: The owner model instance that holds the target field, or ``None`` if not found.
    """

    root: type[FLYNCBaseModel] = FLYNCModel
    node_field_name: str = ""
    flync_path = ""
    parent_path: list[str] = []
    owner_model: FLYNCBaseModel | None = None
    for field_name in valid_path:
        parent_path.append(field_name)
        path = ObjectId(curdir.join(parent_path))
        if not ws.has_object(path):
            if owner_model is not None and hasattr(owner_model, field_name):
                root = FLYNCFactory._default_arg_type(type(owner_model).model_fields[field_name].annotation)
                node_field_name = field_name
            continue
        node_field_name = field_name
        so: SemanticObject = ws.get_object(path)
        flync_path, resolved_root = __resolve_semantic_object(so, field_name)
        if resolved_root is not None:
            root = resolved_root
        elif so.model is None and owner_model is not None and hasattr(owner_model, field_name):
            # The field is registered (e.g. an unset Optional External field) but has no value
            # yet, so fall back to the owner's field annotation for the type. Only applies when
            # so.model is genuinely None -- list fields resolve so.model to the (possibly empty)
            # list itself and must keep the owner as root to match its "field.[]" flync path.
            root = FLYNCFactory._default_arg_type(type(owner_model).model_fields[field_name].annotation)
        if isinstance(so.model, FLYNCBaseModel):
            owner_model = so.model

    return root, node_field_name, flync_path, owner_model


def __get_generated_node(
    root_node: Optional[str | type[FLYNCBaseModel]],
    flync_path: str,
    node_name: str,
    **override_values,
) -> FLYNCBaseModel | None:
    """
    Build a FLYNC node instance matching the given path.

    Searches the available node registry for a node type whose FLYNC paths match ``flync_path``,
    then builds a new instance with the provided overrides.

    Args:
        root_node (str | type[FLYNCBaseModel] | None): Optional root node type or name to constrain the search.
        flync_path (str): The FLYNC path to match (e.g. ``"ethernet_ports.[]"``).
        **override_values: Keyword arguments forwarded to the model factory :meth:`build`.

    Returns:
        FLYNCBaseModel | None: The generated node instance, or ``None`` if no matching node type is found.
    """
    nodes = available_flync_nodes(root_node=root_node)
    for node_info in nodes.values():
        if flync_path in node_info.flync_paths or (not flync_path and not node_info.flync_paths):
            python_type = node_info.python_type
            if safe_issubclass(node_info.python_type, RootModel) and node_name:
                annotation = node_info.python_type.model_fields["root"].annotation
                if node_type := next(
                    (arg for arg in get_args(annotation) if getattr(arg, "__name__", None) == node_name and safe_issubclass(arg, FLYNCBaseModel)),
                    None,
                ):
                    python_type = node_type
            model_factory = Factory.get_factory(python_type)
            return model_factory.build(
                **override_values,
            )
    return None


def __try_append_to(collection, item) -> bool:
    """
    Append or add an item to a list or set collection in-place.

    Args:
        collection: The collection to modify (``list`` or ``set``). ``None`` and other types are silently ignored.
        item: The item to append or add.

    Returns:
        bool: ``True`` if the item is present in the collection after the operation, ``False`` otherwise.
    """
    if isinstance(collection, list):
        collection.append(item)
    elif isinstance(collection, set):
        collection.add(item)
    return item in (collection or [])


def __patch_owner(ws, owner_model, generated_node, override_values, owner_path=""):
    """
    Patch an owner model in place using the override values and the generated node.

    Complex fields that already exist as workspace objects are patched recursively,
    collections are appended to in-place, and everything else is assigned from the
    generated node.

    Args:
        ws (FLYNCWorkspace): The workspace object.
        owner_model: The model to patch.
        generated_node: The generated node providing replacement/derived values.
        override_values (dict): The override values used to build the generated node.
        owner_path (str): The semantic object path of the owner ("" for root es).

    Returns:
        None
    """
    for key, value in override_values.items():
        fname = get_field_name_from_alias(type(owner_model), key)
        if fname not in type(owner_model).model_fields:
            continue
        gen_value = getattr(generated_node, fname, None)
        field_path = f"{owner_path}.{fname}" if owner_path else fname
        if not __patch_existing(ws, owner_model, fname, gen_value, value, field_path):
            setattr(owner_model, fname, gen_value)


def __patch_existing(ws, owner_model, fname, gen_value, value, field_path) -> bool:
    """
    Handle the recursion and in-place collection append cases for :func:`__patch_owner`.

    Args:
        ws (FLYNCWorkspace): The workspace object.
        owner_model: The model to patch.
        fname (str): The resolved field name on the owner.
        gen_value: The generated value for the field.
        value: The raw override value (dict for complex fields, list for collections).
        field_path (str): The fully-qualified path of the field.

    Returns:
        bool: ``True`` if the field was patched here (recurse or append), ``False``
            otherwise so the caller falls back to a plain assignment.
    """
    if isinstance(value, dict) and ws.has_object(ObjectId(field_path)) and ws.get_object(ObjectId(field_path)).model is not None:
        __patch_owner(ws, ws.get_object(ObjectId(field_path)).model, gen_value, value, field_path)
        return True
    if isinstance(value, list) and isinstance(getattr(owner_model, fname, None), (list, set)):
        for item in gen_value or []:
            __try_append_to(getattr(owner_model, fname, None), item)
        return True
    return False


def __patch_same_type_owner(ws, owner_model, generated_node, override_values) -> None:
    """
    Patch an owner in place when the generated node shares its type.

    Args:
        ws (FLYNCWorkspace): The workspace object.
        owner_model: The model to patch.
        generated_node: The generated node providing replacement/derived values.
        override_values (dict): The override values used to build the generated node.

    Returns:
        None
    """
    owner_path = str(objs[0].id) if (objs := ws.get_semantic_objects_from_model(owner_model)) else ""
    __patch_owner(ws, owner_model, generated_node, override_values, owner_path)


def __convert_root_list_element(owner_model, node_field_name, generated_node):
    """
    Wrap the generated node in its RootModel element type when the owner field is a list of RootModels.

    Args:
        owner_model: The parent model that owns the field.
        node_field_name (str): The name of the field on the owner model.
        generated_node: The node to convert.

    Returns:
        The converted node, or the original node when no RootModel element type applies.
    """
    annotation = type(owner_model).model_fields[node_field_name].annotation
    root_model = FLYNCFactory._list_element_flync_type(annotation, RootModel)
    if root_model is None:
        return generated_node
    return __get_generated_node(root_model.__name__, "", "", root=generated_node)


def __empty_collection_for_field(field_info):
    """
    Return a fresh empty collection for a field, preferring its annotation over a list/set default.

    Args:
        field_info: The pydantic field info of the target field.

    Returns:
        A new empty ``list``/``set``, or ``None`` when the field is not a collection.
    """
    empty_collection = FLYNCFactory._empty_collection_for_annotation(field_info.annotation)
    if empty_collection is not None:
        return empty_collection
    field_default = field_info.get_default(call_default_factory=True)
    return field_default if isinstance(field_default, (list, set)) else None


def __ensure_owner_collection(owner_model, node_field_name):
    """
    Return the owner's collection for a field, initializing an unset one first.

    A collection field left unset (e.g. ``Optional[List[X]] = None``) must be initialized before
    appending, otherwise the node would be assigned as a bare element. Validation on assignment may
    store a rebuilt collection, so the value actually held by the owner is re-read afterwards.

    Args:
        owner_model: The parent model that owns the field.
        node_field_name (str): The name of the field on the owner model.

    Returns:
        The owner's collection, or ``None`` when the field is not an initializeable collection.
    """
    current_collection = getattr(owner_model, node_field_name, None)
    if current_collection is not None:
        return current_collection
    field_info = type(owner_model).model_fields.get(node_field_name)
    empty_collection = __empty_collection_for_field(field_info) if field_info is not None else None
    if empty_collection is None:
        return None
    setattr(owner_model, node_field_name, empty_collection)
    return getattr(owner_model, node_field_name, None)


def __attach_child_field(owner_model, node_field_name, generated_node) -> None:
    """
    Attach the generated child to the owner's collection, or assign it when the field is not one.

    Args:
        owner_model: The parent model that owns the field.
        node_field_name (str): The name of the field on the owner model.
        generated_node: The node to attach.

    Returns:
        None
    """
    generated_node = __convert_root_list_element(owner_model, node_field_name, generated_node)
    collection = __ensure_owner_collection(owner_model, node_field_name)
    if not __try_append_to(collection, generated_node):
        setattr(owner_model, node_field_name, generated_node)


def __serialization_path_for_owner(ws, owner_model) -> Path | None:
    """
    Resolve the serialization path of the owner's first semantic object, if any.

    Args:
        ws (FLYNCWorkspace): The workspace object.
        owner_model: The model whose semantic object provides the path.

    Returns:
        Path | None: The resolved serialization path, or ``None`` when the owner has no source.
    """
    objs = ws.get_semantic_objects_from_model(owner_model)
    if not objs:
        return None
    uri = ws.get_source(objs[0].id).uri
    return ws.workspace_root / uri.removesuffix(ws.configuration.flync_file_extension)


def __attach_to_owner(
    ws: FLYNCWorkspace,
    owner_model,
    node_field_name: str,
    generated_node,
    override_values: dict | None = None,
) -> tuple[bool, Path | None, Any]:
    """
    Attach a generated node to its owner model.

    When the generated node is of the same type as the owner, the owner is patched in-place using
    the override values: collections are appended to (e.g. union-list ``connections``), while empty
    or scalar fields are assigned. Otherwise the generated node is treated as a child and attached to
    the owner's ``node_field_name`` field (existing list/assignment behavior).

    Args:
        ws (FLYNCWorkspace): The workspace object.
        owner_model: The parent model that owns the field.
        node_field_name (str): The name of the field on the owner model.
        generated_node: The node to attach.
        override_values (dict | None): The override values used to build the generated node.

    Returns:
        tuple[bool, Path | None, Any]:
            - success flag
            - resolved path for serialization
            - model to be reloaded
    """
    override_values = override_values or {}
    if ws.workspace_root is None:
        return False, None, None

    # Case B - the generated node is the same type as the owner: patch the owner in place.
    if type(owner_model) is type(generated_node):
        __patch_same_type_owner(ws, owner_model, generated_node, override_values)

    # Case A - attach the generated child node to the owner's field.
    elif not hasattr(owner_model, node_field_name):
        return False, None, None
    else:
        __attach_child_field(owner_model, node_field_name, generated_node)

    return True, __serialization_path_for_owner(ws, owner_model), owner_model


def generate_node(
    ws: FLYNCWorkspace,
    node_paths: list[str] = [],
    **override_values,
) -> bool:
    """
    Build and attach a FLYNC node in the workspace.

    Resolves the given path, creates the node using its factory with optional overrides,
    and attaches it to the workspace or parent.

    When the node belongs to a list field on an existing owner model, the node is appended
    to the owner's field and the owner is re-serialized.

    When the generated node is the root model, the workspace root model is replaced.

    Args:
        ws (FLYNCWorkspace): The workspace object in which the node will be generated and attached.
        node_paths (list[str]): A list of path components identifying the target node location.
        Each element may be a dot-separated segment (e.g., ``ecus.0``) or a plain segment (e.g., ``ecus``).
        Defaults to an empty list.
        override_values: Arbitrary keyword arguments used to override default values when building the node via its factory.

    Returns:
        bool: ``True`` if the node was successfully generated and attached,
        ``False`` if the path cannot be resolved or workspace root is ``None``.
    """

    if ws.workspace_root is None:
        return False

    valid_path = __get_valid_path(node_paths)
    root, node_field_name, flync_path, owner_model = __resolve_path(valid_path, ws)

    if generated_node := __get_generated_node(
        root_node=root, flync_path=flync_path, node_name=valid_path[-1] if valid_path else "", **override_values
    ):
        success = True
        model = generated_node
        path: Path | None = Path(sep.join(valid_path))

        if isinstance(generated_node, ws.configuration.root_model):
            ws.flync_model = generated_node
            path = ws.workspace_root
        elif owner_model is not None:
            success, path, model = __attach_to_owner(ws, owner_model, node_field_name, generated_node, override_values)

        if success and path:
            ws.load_flync_model(flync_model=model, file_path=path)
            return True

    return False
