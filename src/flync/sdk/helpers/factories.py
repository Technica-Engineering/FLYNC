"""Polyfactory based factories for FLYNC model nodes.

:class:`FLYNCFactory` builds FLYNC model nodes, :class:`ExternalConnectionFactory` external connections and
:class:`BASET1Factory` BASE-T1 PHYs. They are re-exported by :mod:`generation_helpers`.
"""

from ipaddress import IPv4Address, IPv6Address
from types import UnionType
from typing import Annotated, Any, Literal, Optional, TypeVar, Union, cast, get_args, get_origin

from polyfactory.factories.pydantic_factory import ModelFactory
from pydantic import BaseModel, IPvAnyAddress, RootModel
from pydantic.fields import FieldInfo
from pydantic_core import PydanticUndefined
from pydantic_extra_types.mac_address import MacAddress

from flync.core.datatypes.ipaddress import IPv4AddressEntry
from flync.model.flync_4_ecu.phy import BASET1
from flync.model.flync_4_ecu.sockets import IPv4AddressEndpoint
from flync.model.flync_4_topology.ethernet_topology import EthernetPointToPointConnection
from flync.model.flync_model import FLYNCBaseModel

TModel = TypeVar("TModel", bound=BaseModel)

# The IPv4 multicast block 224.0.0.0/4 (RFC 5771) as integers, so no address literal is parsed per generated value.
_IPV4_MULTICAST_FIRST = 0xE0000000
_IPV4_MULTICAST_LAST = 0xEFFFFFFF
# A unicast address from the IPv6 documentation prefix (RFC 3849), used as the fixed example value.
_IPV6_EXAMPLE_UNICAST = "2001:db8::1"


def safe_issubclass(candidate: object, base) -> bool:
    """
    Safely determine whether a given object is a subclass of a specified base class.
    """
    return isinstance(candidate, type) and issubclass(candidate, base)


def is_union(tp) -> bool:
    """
    Determine whether a given type annotation represents a Union type.
    """

    return tp is Union or tp is UnionType or get_origin(tp) is Union or isinstance(tp, UnionType)


class Factory(object):
    """
    Factory class for managing and generating model-specific factory instances.
    """

    __MODEL_FACTORY_REGISTRY: Optional[dict[type, type[ModelFactory]]] = None
    __FACTORY_MODELS: Optional[list[type[FLYNCBaseModel]]] = None

    @staticmethod
    def build_name(model: type[BaseModel], idx: int = 1):
        """Return a default instance name for *model*, numbered by *idx* when the model has a name field."""
        if "name" not in model.model_fields:
            return model.__name__.lower()
        return f"{model.__name__.lower()}_{idx}"

    @classmethod
    def factory_model_defined(cls, model: type[FLYNCBaseModel]) -> bool:
        """Whether a dedicated factory is registered for *model*."""
        return cls.__FACTORY_MODELS is not None and model in cls.__FACTORY_MODELS

    @classmethod
    def get_factory(cls, model: type) -> type[ModelFactory]:
        """Return the factory for *model*, creating one on demand."""
        if cls.__MODEL_FACTORY_REGISTRY is None:
            cls.__MODEL_FACTORY_REGISTRY = cls.__build_factory_registry()
            cls.__FACTORY_MODELS = [r.__model__ for r in cls.__MODEL_FACTORY_REGISTRY.values()]
        if model not in cls.__MODEL_FACTORY_REGISTRY:
            cls.__MODEL_FACTORY_REGISTRY.update(cls.__build_factory_registry())

        if model not in cls.__MODEL_FACTORY_REGISTRY:
            cls.__MODEL_FACTORY_REGISTRY[model] = cast(
                type[ModelFactory[Any]],
                ModelFactory.create_factory(
                    model=model,
                    bases=(FLYNCFactory,),
                ),
            )

        return cls.__MODEL_FACTORY_REGISTRY[model]

    @classmethod
    def __build_factory_registry(cls) -> dict[type, type[ModelFactory]]:
        """Build the registry mapping each FLYNC model to the factory that produces it."""
        registry = {}

        def __get_all_subclasses(cls):
            """
            Recursively yield all subclasses of a given class.
            """

            for subclass in cls.__subclasses__():
                yield subclass
                yield from __get_all_subclasses(subclass)

        for factory_cls in __get_all_subclasses(ModelFactory):
            model = getattr(factory_cls, "__model__", None)
            if model and safe_issubclass(model, FLYNCBaseModel):
                registry[model] = factory_cls

        return registry


class FLYNCFactory(ModelFactory[FLYNCBaseModel]):
    """
    Specialized factory class for creating instances
    of FLYNCBaseModel subclasses.
    """

    __use_defaults__ = True
    __use_examples__ = True

    @classmethod
    def random_multicast_ipv4(cls):
        """Return a random IPv4 multicast address from the 224.0.0.0/4 block."""
        # Drawn from the factory's own generator, so ``FLYNCFactory.seed_random`` makes the result reproducible.
        return IPv4Address(cls.__random__.randint(_IPV4_MULTICAST_FIRST, _IPV4_MULTICAST_LAST))

    @classmethod
    def get_provider_map(cls):
        """Return polyfactory's provider map with fixed MAC and address example values."""
        original_providers = super().get_provider_map()
        original_providers[MacAddress] = lambda: "11:22:33:44:55:66"
        original_providers[IPv6Address] = lambda: IPv6Address(_IPV6_EXAMPLE_UNICAST)
        original_providers[IPv4Address] = lambda: FLYNCFactory.random_multicast_ipv4()
        original_providers[IPvAnyAddress] = lambda: FLYNCFactory.random_multicast_ipv4()
        return original_providers

    @staticmethod
    def _get_arg_type(field_info: FieldInfo, kwargs: dict):
        """Return the concrete model type selected by the discriminator value in *kwargs*."""
        # The discriminator may sit on an inner layer, as in Optional[Annotated[Union[...], Field(discriminator=...)]],
        # or on each member of a union of discriminated unions (the SOME/IP datatypes).
        discriminator, args = FLYNCFactory.__union_variants(field_info.annotation)
        discriminator = field_info.discriminator or discriminator
        if discriminator is not None and discriminator in kwargs and args:
            for arg in args:
                if safe_issubclass(arg, BaseModel) and discriminator in arg.model_fields:
                    valid, res = FLYNCFactory.__get_field_default_value(arg.model_fields[discriminator])
                    if valid and res == kwargs[discriminator]:
                        return arg

        return FLYNCFactory._default_arg_type(field_info.annotation)

    @staticmethod
    def _default_arg_type(arg):
        """
        Resolve the most appropriate argument type from a typing annotation.

        Args:
            arg (Any): A type annotation, possibly a Union or generic type.

        Returns:
            Any: The resolved type, either a factory-defined model,
        """

        if args := get_args(arg):
            for a in args:
                if Factory.factory_model_defined(a):
                    return a
            if arg1 := [t for t in [IPv4AddressEndpoint, IPv4AddressEntry, IPv4Address] if t in args]:
                arg = arg1[0]
            else:
                arg = FLYNCFactory._default_arg_type(next(a for a in args if a is not type(None)))
        return arg

    @staticmethod
    def _list_element_flync_type(annotation, cls: type[TModel]) -> type[TModel] | None:
        """
        Return the element type when ``annotation`` is a list of FLYNCBaseModel subclasses.

        Handles both bare ``List[X]`` and ``Optional[List[X]]`` (whose origin is a Union), returning ``X`` when it is a FLYNCBaseModel
        subclass and ``None`` otherwise.

        Args:
            annotation: The field type annotation.

        Returns:
            type | None: The list element type, or ``None`` if the annotation is not a list of FLYNC models.
        """

        candidates = [a for a in get_args(annotation) if a is not type(None)] if is_union(annotation) else [annotation]
        for candidate in candidates:
            if (get_origin(candidate) or candidate) is list:
                arg_type = FLYNCFactory._default_arg_type(candidate)
                if safe_issubclass(arg_type, cls):
                    return arg_type
        return None

    @staticmethod
    def __union_variants(annotation):
        """
        Flatten nested ``Annotated`` and ``Union`` layers into their member types.

        Args:
            annotation: A type annotation, possibly a union of discriminated unions.

        Returns:
            tuple[str | None, list]: The first discriminator found on an inner layer, else ``None``,
            and the member types.
        """

        plain, meta = FLYNCFactory.__as_plain_and_meta(annotation)
        discriminator = meta.discriminator if meta is not None and isinstance(meta.discriminator, str) else None
        if not is_union(plain):
            return discriminator, [plain]
        variants = []
        for member in get_args(plain):
            inner, members = FLYNCFactory.__union_variants(member)
            discriminator = discriminator or inner
            variants.extend(members)
        return discriminator, variants

    @staticmethod
    def __as_plain_and_meta(arg):
        """
        Unwrap a single ``Annotated`` layer, returning the base annotation and any ``FieldInfo`` metadata.

        Args:
            arg: A type annotation, possibly ``Annotated[T, ...]``.

        Returns:
            tuple[Any, FieldInfo | None]: The base annotation and, when present, the ``FieldInfo``
            metadata (e.g. carrying a discriminator), else ``None``.
        """

        if get_origin(arg) is Annotated:
            args = get_args(arg)
            return args[0], args[1] if len(args) > 1 and isinstance(args[1], FieldInfo) else None
        return arg, None

    @staticmethod
    def _strip_annotated(annotation):
        """
        Unwrap nested ``Annotated`` layers, returning the underlying annotation.

        ``Annotated[T, ...]`` may wrap an ``Optional[List[...]]`` at the field level (e.g.
        ``Annotated[Optional[List[X]], External(...)]``). Strip all ``Annotated`` metadata so the
        wrapped list/union/type can be inspected by the list-element resolvers.

        Args:
            annotation: The field type annotation.

        Returns:
            Any: The annotation with all ``Annotated`` metadata removed.
        """

        while get_origin(annotation) is Annotated:
            annotation = get_args(annotation)[0]
        return annotation

    @staticmethod
    def __contains_none_type(annotation) -> bool:
        """Return ``True`` when ``annotation`` (after stripping ``Annotated``) is an optional type."""
        return type(None) in get_args(FLYNCFactory._strip_annotated(annotation))

    @staticmethod
    def _list_element_annotation(annotation):
        """
        Return the element annotation of a (possibly optional) list annotation, else ``None``.

        Handles bare ``List[X]``, ``Optional[List[X]]`` and fields whose list is wrapped in
        ``Annotated``/``External`` metadata (e.g. ``Annotated[Optional[List[X]], External(...)]``).

        Args:
            annotation: The field type annotation.

        Returns:
            type | None: The list element type, or ``None`` if the annotation is not a list.
        """

        annotation = FLYNCFactory._strip_annotated(annotation)
        candidates = [a for a in get_args(annotation) if a is not type(None)] if is_union(annotation) else [annotation]
        for candidate in candidates:
            if (get_origin(candidate) or candidate) is list:
                return get_args(candidate)[0]
        return None

    @staticmethod
    def _empty_collection_for_annotation(annotation):
        """
        Return a fresh empty ``list`` or ``set`` matching a (possibly optional) collection annotation.

        Handles bare ``List[X]``/``Set[X]``, ``Optional[...]`` and ``Annotated[...]`` wrapping, so a
        collection field whose declared default is ``None`` can still be initialized before a
        generated child is appended.

        Args:
            annotation: The field type annotation.

        Returns:
            list | set | None: The matching empty collection, or ``None`` when the annotation is not
            a list/set collection.
        """

        annotation = FLYNCFactory._strip_annotated(annotation)
        candidates = [a for a in get_args(annotation) if a is not type(None)] if is_union(annotation) else [annotation]
        for candidate in candidates:
            origin = get_origin(candidate) or candidate
            if origin is list:
                return []
            if origin is set:
                return set()
        return None

    @staticmethod
    def __is_union_list_element(elem_annotation) -> bool:
        """
        Determine whether a list element is a union of FLYNC models or a RootModel wrapping one.

        Args:
            elem_annotation: The list element type annotation.

        Returns:
            bool: ``True`` when the element is a union of FLYNC models or a RootModel whose ``root`` is such a union.
        """

        base, _ = FLYNCFactory.__as_plain_and_meta(elem_annotation)
        if safe_issubclass(base, RootModel):
            root_field = base.model_fields.get("root")
            return (
                root_field is not None
                and is_union(root_field.annotation)
                and any(safe_issubclass(a, FLYNCBaseModel) for a in get_args(root_field.annotation))
            )
        if is_union(base):
            return any(safe_issubclass(a, FLYNCBaseModel) for a in get_args(base))
        return False

    @staticmethod
    def __resolve_list_element(elem_annotation, kw: dict):
        """
        Resolve the concrete model type (and optional RootModel wrapper) for a single list item.

        For a RootModel wrapping a union, the concrete member is selected with :meth:`_get_arg_type`
        using the union's discriminator value found in ``kw``; the RootModel class is returned as the
        wrapper to re-wrap the built member.

        Args:
            elem_annotation: The list element type annotation.
            kw (dict): Per-item override values.

        Returns:
            tuple[type, type | None]: A ``(concrete_type, wrapper_type)`` pair where ``wrapper_type`` is
            the RootModel class to wrap the built member in, or ``None`` when no wrapping is needed.
        """

        base, meta = FLYNCFactory.__as_plain_and_meta(elem_annotation)
        if safe_issubclass(base, RootModel):
            root_field = base.model_fields["root"]
            concrete = FLYNCFactory._get_arg_type(root_field, kw)
            return concrete, base
        if is_union(base):
            if isinstance(meta, FieldInfo) and meta.discriminator:
                field_info = FieldInfo(annotation=base, discriminator=meta.discriminator)
                base = FLYNCFactory._get_arg_type(field_info, kw)
            else:
                base = FLYNCFactory._default_arg_type(base)
        return base, None

    @staticmethod
    def __get_field_default_value(field_info: FieldInfo) -> tuple[bool, Any]:
        """
        Determine the default value for a Pydantic field.

        Args:
            field_info (FieldInfo): The Pydantic field metadata object.

        Returns:
            tuple[bool, Any]:
                - `bool`: Whether a valid default value was found.
                - `Any`: The resolved default value, or `None` if unavailable.
        """

        args = get_args(field_info.annotation)
        is_optional = type(None) in args
        # Lists of FLYNC models are scaffolded with generated elements rather than left at their (empty) default, so nested structures such as
        # a controller's interfaces appear in the template and cross-field validators (e.g. "at least one interface") are satisfied.
        if FLYNCFactory._list_element_flync_type(field_info.annotation, FLYNCBaseModel) is not None and not is_optional:
            return (False, None)
        valid, result = (False, None)
        if field_info.default is not PydanticUndefined:
            valid, result = (True, field_info.default)
        elif field_info.default_factory is not None and is_optional:
            valid, result = (True, field_info.default_factory())  # type: ignore[call-arg]
        elif field_info.examples:
            valid, result = (True, field_info.examples[0])
        elif is_optional:
            valid, result = (True, None)

        return (valid, result)

    @staticmethod
    def _get_field_value_list(field_info, kw_list: list) -> tuple[bool, Any]:
        """
        Generate a default list of values for a Pydantic field when the type annotation indicates a list of FLYNCBaseModel subclasses.

        Each item is built from its own override dict, allowing a list whose element type is a
        union (or a RootModel wrapping a union) to produce items of the matching concrete member.

        Args:
            field_info (FieldInfo): Metadata about the Pydantic field.
            kw_list (list): list of override values.

        Returns:
            tuple[bool, Any]:
                - `bool`: Whether a valid list of values was generated.
                - `Any`: The generated list of model instances.
        """

        elem_annotation = FLYNCFactory._list_element_annotation(field_info.annotation)
        base_elem, _ = FLYNCFactory.__as_plain_and_meta(elem_annotation) if elem_annotation else (None, None)

        # Validation checks
        is_single = safe_issubclass(base_elem, FLYNCBaseModel) if base_elem else False
        is_union_elem = FLYNCFactory.__is_union_list_element(elem_annotation) if elem_annotation else False

        valid_annotation = elem_annotation and (is_single or is_union_elem)
        if not valid_annotation:
            return False, None

        # Optional lists: skip scaffolding if no overrides
        if not kw_list and (not is_single or FLYNCFactory.__contains_none_type(field_info.annotation)):
            return False, None

        length = len(kw_list)
        min_length = length or FLYNCFactory.__min_length_list(field_info)
        items = []
        try:
            for idx in range(1, min_length + 1):
                kw = kw_list[idx - 1] if kw_list else {}
                items.append(FLYNCFactory._get_field_value_list_item(idx, elem_annotation, kw))
            result = items
        except Exception:
            result = FLYNCFactory.__fallback_list_value(field_info)

        return True, result

    @staticmethod
    def _get_field_value_list_item(idx: int, elem_annotation, kw: dict) -> Any:
        """
        Generate a item list from its own override dict.

        Args:
            idx (int): item index.
            field_info (FieldInfo): Metadata about the Pydantic field.
            kw (list): the override values.

        Returns:
            - `Any`: The generated item list of model instance.
        """
        concrete, wrapper = FLYNCFactory.__resolve_list_element(elem_annotation, kw)
        if "name" in concrete.model_fields and "name" not in kw:
            kw["name"] = Factory.build_name(concrete, idx=idx)
        built = Factory.get_factory(concrete).build(**kw)
        if wrapper is not None:
            built = Factory.get_factory(wrapper).build(root=built)
        return built

    @staticmethod
    def __fallback_list_value(field_info):
        """
        Return the declared default for a list field that could not be scaffolded.

        Raises the original exception when no default is available.
        """
        if field_info.default is not PydanticUndefined:
            return field_info.default
        if field_info.default_factory is not None:
            return field_info.default_factory()
        raise

    @staticmethod
    def __min_length_list(field_info: FieldInfo) -> int:
        """
        Determine the minimum list length for a Pydantic field.

        Args:
            field_info (FieldInfo): The Pydantic field metadata object.

        Returns:
            int: The minimum list length, either from metadata or the default of `1`.
        """

        min_length = 1
        if field_info.metadata is None:
            return min_length
        for m in field_info.metadata:
            if length := getattr(m, "min_length", None):
                return length
        return min_length

    @staticmethod
    def __get_field_value(
        model: type[BaseModel],
        field_name: str,
        field_info: FieldInfo,
    ) -> tuple[bool, Any]:
        """Return whether a value can be generated for the field, and the generated value."""
        field_name = field_info.alias or field_name
        valid, value = FLYNCFactory.__get_field_default_value(field_info)
        if valid:
            return valid, value

        origin_type = get_origin(field_info.annotation) or field_info.annotation
        if origin_type is list or is_union(origin_type) or origin_type is Literal:
            arg_type = FLYNCFactory._get_arg_type(field_info, {})
            valid, value = FLYNCFactory._get_field_value_list(field_info, [])
            if valid:
                return valid, value
            elif origin_type is Literal:
                valid, value = True, arg_type
            elif safe_issubclass(arg_type, FLYNCBaseModel) and is_union(origin_type):
                valid, value = True, Factory.get_factory(arg_type).build()
            else:
                valid, value = True, []
        elif isinstance(origin_type, type) and issubclass(origin_type, FLYNCBaseModel):
            valid, value = True, Factory.get_factory(origin_type).build()
        elif field_name == "name":
            name = Factory.build_name(model=model)
            valid, value = True, name

        return valid, value

    @staticmethod
    def __resolve_key(field_name: str, field_info: Any, kwargs: dict) -> str | None:
        """Resolve the key to look up in kwargs, checking alias, discriminator, then field name."""
        alias = field_info.alias
        if alias and alias in kwargs:
            return alias
        if isinstance(field_info.discriminator, str) and field_info.discriminator in kwargs:
            return field_info.discriminator
        return field_name if field_name in kwargs else None

    @staticmethod
    def __build_nested_model(field_info, value: dict):
        """Build a nested FLYNCBaseModel from a dict override value."""
        field_type = FLYNCFactory._get_arg_type(field_info, value)
        if not safe_issubclass(field_type, FLYNCBaseModel):
            return value
        return Factory.get_factory(field_type).build(**value)

    @classmethod
    def __build_nested_list(cls, field_info, kw_list: list):
        """Build a list of FLYNCBaseModel items from a list override value."""

        built = [kw for kw in kw_list if not isinstance(kw, dict)]
        new_kw_list = [kw for kw in kw_list if isinstance(kw, dict)]
        if new_kw_list and not built:
            valid, result = cls._get_field_value_list(field_info, new_kw_list)
            if valid:
                built.extend(result)
        return built

    @classmethod
    def __consume_provided_fields(cls, kwargs: dict):
        """Consume kwargs, recursively building nested dict/list overrides."""
        new_kwargs = {}
        pending_fields = {}

        for field_name, field_info in cls.__model__.model_fields.items():
            if field_info.exclude:
                continue

            key = cls.__resolve_key(field_name, field_info, kwargs)
            if key is None:
                pending_fields[field_name] = field_info
                continue

            value = kwargs.pop(key)
            if isinstance(value, dict):
                value = cls.__build_nested_model(field_info, value)
            elif isinstance(value, list):
                value = cls.__build_nested_list(field_info, value)

            new_kwargs[field_name] = value

        return new_kwargs, pending_fields

    @classmethod
    def build(cls, **kwargs):
        """Build a model instance, expanding nested dict/list overrides and generated defaults."""
        # Handle provided values first (including nested dict/list overrides)
        new_kwargs, pending_fields = cls.__consume_provided_fields(kwargs)

        for fname, finfo in pending_fields.items():
            has_value, value = FLYNCFactory.__get_field_value(cls.__model__, fname, finfo)
            if has_value:
                new_kwargs[fname] = value

        obj = super().build(**new_kwargs)
        return obj


class ExternalConnectionFactory(FLYNCFactory):
    """
    Factory for ExternalConnection model.
    """

    __model__ = EthernetPointToPointConnection

    @classmethod
    def build(cls, **kwargs):
        """Build an external connection, defaulting both ports."""
        kwargs.setdefault("ecu1_port", "port1")
        kwargs.setdefault("ecu2_port", "port2")
        return super().build(**kwargs)


class BASET1Factory(FLYNCFactory):
    """
    Factory for BASET1 model.
    """

    __model__ = BASET1

    @classmethod
    def build(cls, **kwargs):
        """Build a BASE-T1 PHY instance."""
        return super().build(**kwargs)
