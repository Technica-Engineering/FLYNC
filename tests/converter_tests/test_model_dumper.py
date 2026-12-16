"""Tests for flync.sdk.utils.model_dumper — dump_model_with_discriminators."""

from typing import Annotated
from unittest.mock import MagicMock, patch

from pydantic import BaseModel, Field, TypeAdapter

from flync.model.flync_4_bus.flexray_cluster import FlexRayFrame, FlexRayFrameTiming
from flync.model.flync_4_diagnostics.uds.services import DiagnosticSessionControlService, DiagnosticSessionDefinition, UDSServiceEntry
from flync.model.flync_4_ecu.mii import USGMII, USGMIIChannel
from flync.model.flync_4_ecu.port_extender import TaggedUplink
from flync.model.flync_4_power.power import PowerInput
from flync.sdk.utils.model_dumper import dump_model_with_discriminators


class SimpleModel(BaseModel):
    """Simple test model with discriminator field."""

    name: str
    kind: str = Field(default="default_kind")


class TestDumpModelWithDiscriminators:
    def test_normal_dump_without_graph(self):
        """Test basic dump when graph is unavailable."""
        model = SimpleModel(name="test")
        result = dump_model_with_discriminators(model)
        assert result["name"] == "test"
        assert result["kind"] == "default_kind"

    def test_preserves_model_dump_kwargs(self):
        """Test that kwargs are passed through to model_dump."""
        model = SimpleModel(name="test", kind="custom")
        result = dump_model_with_discriminators(model, exclude={"kind"})
        assert "name" in result
        assert "kind" not in result

    def test_handles_import_error_on_flync_model(self):
        """Test graceful fallback when FLYNCModel import fails."""
        model = SimpleModel(name="test")
        with patch("flync.model.FLYNCModel", side_effect=ImportError("No module")):
            result = dump_model_with_discriminators(model)
            assert result["name"] == "test"

    def test_handles_graph_unavailable(self):
        """Test fallback when get_model_dependency_graph raises exception."""
        model = SimpleModel(name="test")

        with patch("flync.sdk.utils.model_dependencies.get_model_dependency_graph") as mock_graph:
            mock_graph.side_effect = Exception("Graph cache not available")
            result = dump_model_with_discriminators(model)
            assert result["name"] == "test"

    def test_handles_attribute_error_on_graph_fields(self):
        """Test when graph doesn't have fields_info attribute."""
        model = SimpleModel(name="test")

        with patch("flync.sdk.utils.model_dependencies.get_model_dependency_graph") as mock_graph:
            mock_graph.return_value = MagicMock(spec=[])  # No fields_info attribute
            result = dump_model_with_discriminators(model)
            assert result["name"] == "test"

    def test_model_not_in_graph(self):
        """Test when model class is not in the dependency graph."""
        model = SimpleModel(name="test")

        with patch("flync.sdk.utils.model_dependencies.get_model_dependency_graph") as mock_graph:
            mock_graph_instance = MagicMock()
            mock_graph_instance.fields_info = {}  # Model not in graph
            mock_graph.return_value = mock_graph_instance

            result = dump_model_with_discriminators(model)
            assert result["name"] == "test"

    def test_node_info_without_discriminators(self):
        """Test when node_info exists but has no discriminator fields."""
        model = SimpleModel(name="test")

        with patch("flync.sdk.utils.model_dependencies.get_model_dependency_graph") as mock_graph:
            mock_node_info = MagicMock()
            mock_node_info.discriminator_fields = set()

            mock_graph_instance = MagicMock()
            mock_graph_instance.fields_info = {"SimpleModel": mock_node_info}
            mock_graph.return_value = mock_graph_instance

            result = dump_model_with_discriminators(model)
            assert result["name"] == "test"

    def test_updates_model_fields_set_when_discriminators_found(self):
        """Test that discriminator fields are added to model_fields_set."""
        model = SimpleModel(name="test")

        with patch("flync.sdk.utils.model_dependencies.get_model_dependency_graph") as mock_graph:
            mock_node_info = MagicMock()
            mock_node_info.discriminator_fields = {"kind"}

            mock_graph_instance = MagicMock()
            mock_graph_instance.fields_info = {"SimpleModel": mock_node_info}
            mock_graph.return_value = mock_graph_instance

            result = dump_model_with_discriminators(model)

            assert result["name"] == "test"
            assert result["kind"] == "default_kind"

    def test_mode_json_parameter(self):
        """Test that mode='json' is passed through to model_dump."""
        model = SimpleModel(name="test")
        result = dump_model_with_discriminators(model, mode="json")
        assert isinstance(result, dict)
        assert result["name"] == "test"

    def test_exclude_unset_parameter(self):
        """Test that exclude_unset parameter works correctly."""
        model = SimpleModel(name="test")
        result = dump_model_with_discriminators(model, exclude_unset=True)
        assert "name" in result
        assert result["name"] == "test"


def test_single_value_literal_tag_is_written_even_when_default():
    """A single-value Literal tag identifies the union member on disk, so it is written although it is defaulted."""

    frame = FlexRayFrame(name="Frame_FrEvent", length=8, timings=[FlexRayFrameTiming(slot_id=120)])

    assert dump_model_with_discriminators(frame, mode="json", exclude_unset=True)["type"] == "flexray"


def test_numeric_literal_value_constraint_keeps_the_exclude_unset_rule():
    """``cycle_repetition`` is ``Literal[1, 2, 4, ...]``, a value constraint, not a union tag.

    Treating it as a discriminator wrote ``cycle_repetition: 1`` into every dumped FlexRay reference and
    broke the workspace round trip, which expects an unset default to be left out.
    """

    unset = dump_model_with_discriminators(FlexRayFrameTiming(slot_id=1), mode="json", exclude_unset=True)
    assert unset == {"slot_id": 1}

    explicit = dump_model_with_discriminators(FlexRayFrameTiming(slot_id=5, cycle_repetition=2), mode="json", exclude_unset=True)
    assert explicit == {"slot_id": 5, "cycle_repetition": 2}


def test_numeric_tag_of_callable_discriminator_survives_round_trip():
    """The UDS services pick their member by the numeric ``sid`` (a callable discriminator), so ``sid`` must be written.

    Without it, a service built in code is dumped without ``sid`` and reloads as a ``GenericUDSService``, which fails.
    """

    service = DiagnosticSessionControlService(sessions=[DiagnosticSessionDefinition(name="default", id=1)])

    dumped = dump_model_with_discriminators(service, mode="json", exclude_unset=True)

    assert dumped["sid"] == 0x10
    assert isinstance(TypeAdapter(UDSServiceEntry).validate_python(dumped), DiagnosticSessionControlService)


def test_multi_value_discriminator_named_by_union_survives_round_trip():
    """``USGMII.type`` has two values and is the ``discriminator="type"`` of the MII unions, so it is written when defaulted."""

    mii = USGMII(mode="mac", channels=[USGMIIChannel(speed=1000)])

    dumped = dump_model_with_discriminators(mii, mode="json", exclude_unset=True)

    assert dumped["type"] == "q_usgmii"
    uplink_mii = TaggedUplink.model_fields["mii_config"]
    assert isinstance(TypeAdapter(Annotated[uplink_mii.annotation, uplink_mii]).validate_python(dumped), USGMII)


def test_multi_value_literal_constraint_is_not_forced():
    """A multi-value Literal that no union names (``PowerInput.usage``) follows the exclude_unset rule."""

    dumped = dump_model_with_discriminators(PowerInput(name="in", power_plane="kl30"), mode="json", exclude_unset=True)

    assert "usage" not in dumped
