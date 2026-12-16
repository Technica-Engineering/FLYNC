"""Regression tests for the model dependency graph utilities."""

from typing import Annotated, List, Literal, Optional, Union

import pytest
from pydantic import BaseModel, Field

from flync.core.annotations import External, OutputStrategy
from flync.model.flync_4_bus.flexray_cluster import FlexRayFrame
from flync.model.flync_4_diagnostics.uds.services import DiagnosticSessionControlService
from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef
from flync.model.flync_4_power.power import PowerInput
from flync.sdk.utils.model_dependencies import ModelDependencyGraph, discriminator_fields, named_discriminators


class _Widget(BaseModel):
    name: str = ""


class _ExternalHost(BaseModel):
    # same field name as the inline host, but externally serialized
    widgets: Annotated[List[_Widget], External(output_structure=OutputStrategy.SINGLE_FILE)] = []


class _InlineHost(BaseModel):
    # same field name, plain inline
    widgets: List[_Widget] = []


class _Root(BaseModel):
    external: _ExternalHost = _ExternalHost()
    inline: _InlineHost = _InlineHost()


def test_parent_from_child_prefers_external_parent():
    """A field name shared by an external and an inline parent must resolve to
    the external-carrying parent deterministically.

    parent_from_child feeds rebuild_type_from_parent, which reconstructs the
    on-disk wrapper for external fields; if the inline parent won instead, the
    external files would be validated against the bare element type and
    silently dropped. reverse_tree values are sets, so the pre-fix plain
    iteration order varied with class allocation order — this locks it in.
    """

    graph = ModelDependencyGraph(_Root)
    assert _Widget in graph.reverse_tree
    assert {_ExternalHost, _InlineHost} <= graph.reverse_tree[_Widget]  # both are genuine candidates
    assert graph.parent_from_child(_Widget, "widgets") is _ExternalHost


@pytest.mark.parametrize(
    ("model", "expected"),
    [
        pytest.param(FlexRayFrame, {"type"}, id="single-value-string-tag"),
        pytest.param(DiagnosticSessionControlService, {"service", "sid"}, id="single-value-numeric-tag"),
        pytest.param(FlexRayFrameRef, set(), id="multi-value-numeric-constraint"),
        pytest.param(PowerInput, set(), id="multi-value-string-constraint"),
    ],
)
def test_discriminator_fields_are_single_value_literals(model, expected):
    """A single-value ``Literal`` is a constant tag and is always written to the YAML; a multi-value one is a value constraint.

    Treating ``cycle_repetition: Literal[1, 2, 4, ...]`` as a tag made the dumper write ``cycle_repetition: 1`` for every
    FlexRay reference and broke the workspace round trip. Numeric tags must still count: the UDS services pick their
    member by ``sid`` through a callable discriminator.
    """

    assert discriminator_fields(model) == expected


class _Plain(BaseModel):
    kind: Literal["plain", "fancy"] = "plain"


class _Other(BaseModel):
    kind: Literal["other"] = "other"


class _NamedHost(BaseModel):
    item: Optional[Annotated[Union[_Plain, _Other], Field(discriminator="kind")]] = None


class _FieldLevelHost(BaseModel):
    items: List[_Plain | _Other] = Field(default_factory=list)
    single: _Plain | _Other = Field(default_factory=_Plain, discriminator="kind")


def test_named_discriminators_follow_annotated_and_field_level_discriminators():
    """The discriminator a union names is found on an inner ``Annotated`` layer and on the field itself."""

    assert named_discriminators(_NamedHost.model_fields["item"].annotation) == {_Plain: {"kind"}, _Other: {"kind"}}
    assert named_discriminators(_FieldLevelHost.model_fields["items"].annotation) == {}
    assert named_discriminators(_FieldLevelHost.model_fields["single"].annotation, "kind") == {_Plain: {"kind"}, _Other: {"kind"}}


def test_graph_records_multi_value_discriminator_named_by_a_union():
    """``_Plain.kind`` has two values, so only the union naming it makes it a discriminator in the graph."""

    graph = ModelDependencyGraph(_NamedHost)

    assert graph.fields_info["_Plain"].discriminator_fields == {"kind"}
    assert graph.fields_info["_Other"].discriminator_fields == {"kind"}
