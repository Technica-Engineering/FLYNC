import pydantic_yaml
import pytest

from flync.model.datatypes.base import Datatype
from flync.model.flync_4_someip import (
    DynamicLengthArray,
    FireAndForgetMethod,
    FixedLengthArray,
    Method,
    RequestResponseMethod,
    SInt8,
    SInt16,
    SInt32,
    Struct,
    UInt8,
    UInt16,
    UInt32,
)


@pytest.fixture(autouse=True)
def reset_unique_name_cache():
    Method.NAMES = set()
    Datatype.NAMES = set()


def test_simple_method():
    # Method is a abstractclass, so we should not be able to instantiate it
    with pytest.raises(TypeError, match="Can't instantiate abstract class Method.*"):
        m = Method(type="request_response", method_id=0x123, name="this shall not work")


@pytest.mark.parametrize(
    "input_params",
    [
        pytest.param([], id="None"),  # No input type
        pytest.param([UInt8()], id="UInt8"),
        pytest.param([UInt8(bit_size=7)], id="UInt8[7bit]"),
        pytest.param([UInt16(name="UINT16")], id="UInt16"),
        pytest.param([UInt16(name="UINT16", bit_size=12)], id="UInt16[12bit]"),
        pytest.param([UInt32(name="UINT_32")], id="UInt32"),
        pytest.param([UInt32(name="UINT_32", bit_size=31)], id="UInt32[31bit]"),
        pytest.param([SInt8(name="SINT8")], id="SInt8"),
        pytest.param([SInt8(name="SINT8", bit_size=7)], id="SInt8"),
        pytest.param([SInt16(name="SINT_16")], id="SInt16"),
        pytest.param([SInt16(name="SINT16", bit_size=12)], id="SInt16"),
        pytest.param([SInt32(name="SINT_32")], id="SInt32"),
        pytest.param([SInt32(name="SINT_32", bit_size=31)], id="SInt32"),
        pytest.param(
            [Struct(name="STRUCT", members=[UInt8(name="UINT8")])], id="Struct"
        ),
        pytest.param(
            [
                FixedLengthArray(
                    name="ARRAY", element_type=UInt8(name="UINT8"), length=2
                )
            ],
            id="Array",
        ),
        pytest.param(
            [None], id="Invalid dict containing None", marks=pytest.mark.xfail
        ),
        pytest.param(10, id="Invalid input int", marks=pytest.mark.xfail),
    ],
)
class TestFireForgetMethod:
    def test_fire_forget_method_input_params(self, input_params):
        """we just try to parse the Method to see how it handles our input"""
        FireAndForgetMethod(name="r&r", method_id=0x123, input_parameters=input_params)

    def test_fire_forget_method_from_yaml_matches_constructed(self, input_params):
        f = FireAndForgetMethod(
            name="r&r", method_id=0x123, input_parameters=input_params
        )
        yaml_representation = pydantic_yaml.to_yaml_str(f)
        print(yaml_representation)
        from_yaml = pydantic_yaml.parse_yaml_raw_as(
            FireAndForgetMethod, yaml_representation
        )
        assert from_yaml.model_dump() == f.model_dump()


@pytest.mark.parametrize(
    "input_params,output_params",
    [
        pytest.param(
            [], [], id="None", marks=pytest.mark.xfail
        ),  # No return value, forbidden
        pytest.param([UInt8(name="UINT8")], [UInt8(name="UINT8")], id="UInt8"),
        pytest.param(
            [UInt8(name="UINT8", bit_size=7)], [UInt8(name="UINT8")], id="UInt8[7bit]"
        ),
        pytest.param([UInt16(name="UINT16")], [UInt16(name="UINT16")], id="UInt16"),
        pytest.param(
            [UInt16(name="UINT16", bit_size=12)],
            [UInt16(name="UINT16")],
            id="UInt16[12bit]",
        ),
        pytest.param([UInt32(name="UINT32")], [UInt32(name="UINT32")], id="UInt32"),
        pytest.param(
            [UInt32(name="UINT32", bit_size=31)],
            [UInt32(name="UINT32")],
            id="UInt32[31bit]",
        ),
        pytest.param([SInt8(name="SINT8")], [SInt8(name="SINT8")], id="SInt8"),
        pytest.param(
            [SInt8(name="SINT8", bit_size=7)], [SInt8(name="SINT8")], id="SInt8"
        ),
        pytest.param([SInt16(name="SINT16")], [SInt16(name="SINT16")], id="SInt16"),
        pytest.param(
            [SInt16(name="SINT16", bit_size=12)], [SInt16(name="SINT16")], id="SInt16"
        ),
        pytest.param([SInt32(name="SINT32")], [SInt32(name="SINT32")], id="SInt32"),
        pytest.param(
            [SInt32(name="SINT32", bit_size=31)], [SInt32(name="SINT32")], id="SInt32"
        ),
        pytest.param(
            [Struct(name="STRUCT", members=[UInt8(name="UINT8")])],
            [Struct(name="STRUCT", members=[UInt8(name="UINT8")])],
            id="Struct",
        ),
        pytest.param(
            [
                FixedLengthArray(
                    name="ARRAY", element_type=UInt8(name="UINT8"), length=2
                )
            ],
            [
                FixedLengthArray(
                    name="ARRAY", element_type=UInt8(name="UINT8"), length=2
                )
            ],
            id="Array",
        ),
        pytest.param(
            [None], None, id="Invalid dict containing None", marks=pytest.mark.xfail
        ),
        pytest.param(10, None, id="Invalid input int", marks=pytest.mark.xfail),
    ],
)
class TestRequestAndResponseMethod:
    def test_fire_forget_method_input_params(self, input_params, output_params):
        """we just try to parse the Method to see how it handles our input"""
        RequestResponseMethod(
            name="r&r",
            method_id=0x123,
            input_parameters=input_params,
            output_parameters=output_params,
        )

    def test_fire_forget_method_from_yaml_matches_constructed(
        self, input_params, output_params
    ):
        f = RequestResponseMethod(
            name="r&r",
            method_id=0x123,
            input_parameters=input_params,
            output_parameters=output_params,
        )
        yaml_representation = pydantic_yaml.to_yaml_str(f)
        from_yaml = pydantic_yaml.parse_yaml_raw_as(
            RequestResponseMethod, yaml_representation
        )
        assert from_yaml.model_dump() == f.model_dump()
