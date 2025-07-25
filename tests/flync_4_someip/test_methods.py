# import pytest
# import pydantic_yaml
# from flync.flync_4_someip import Method, RequestResponseMethod, FireAndForgetMethod, \
#     UInt8, UInt16, UInt32, SInt8, SInt16, SInt32, Struct, DynamicLengthArray, FixedLengthArray

# def test_simple_method():
#     # Method is a abstractclass, so we should not be able to instantiate it
#     with pytest.raises(
#             TypeError, 
#             match="Can't instantiate abstract class Method.*"):
#         m = Method(
#             type='request_response',
#             method_id=0x123,
#             name='this shall not work'
#         )

# @pytest.mark.parametrize(
#     'input_params', 
#     [
#         pytest.param(None, id='None'), # No input type
#         pytest.param({}, id='Empty dict'), # empty dict, same as None
#         pytest.param({'a': UInt8()}, id='UInt8'),
#         pytest.param({'a': UInt8(bit_size=7)}, id='UInt8[7bit]'),
#         pytest.param({'a': UInt16()}, id= "UInt16"),
#         pytest.param({'a': UInt16(bit_size=12)}, id= "UInt16[12bit]"),
#         pytest.param({'a': UInt32()}, id= "UInt32"),
#         pytest.param({'a': UInt32(bit_size=31)}, id= "UInt32[31bit]"),
#         pytest.param({'a': SInt8()}, id= "SInt8"),
#         pytest.param({'a': SInt8(bit_size=7)}, id= "SInt8"),
#         pytest.param({'a': SInt16()}, id= "SInt16"),
#         pytest.param({'a': SInt16(bit_size=12)}, id= "SInt16"),
#         pytest.param({'a': SInt32()}, id= "SInt32"),
#         pytest.param({'a': SInt32(bit_size=31)}, id= "SInt32"),
#         pytest.param({'a': Struct(members={'b': UInt8()})}, id= "Struct"),
#         pytest.param({'a': FixedLengthArray(element_type=UInt8(), length=2)}, id= "Array"),
#         pytest.param({'a': None}, id= "Invalid dict containing None", marks=pytest.mark.xfail),
#         pytest.param(10, id= "Invalid input int", marks=pytest.mark.xfail),
#     ]
# )
# class TestFireForgetMethod:
#     def test_fire_forget_method_input_params(self, input_params):
#         """we just try to parse the Method to see how it handles our input"""
#         FireAndForgetMethod(
#             name='r&r',
#             method_id=0x123,
#             input_parameters=input_params
#         )

#     def test_fire_forget_method_from_yaml_matches_constructed(self, input_params):
#         f = FireAndForgetMethod(
#             name='r&r',
#             method_id=0x123,
#             input_parameters=input_params
#         )
#         yaml_representation = pydantic_yaml.to_yaml_str(f)
#         from_yaml = pydantic_yaml.parse_yaml_raw_as(FireAndForgetMethod, yaml_representation)
#         assert from_yaml.model_dump() == f.model_dump()

# @pytest.mark.parametrize(
#     'input_params,output_params', 
#     [
#         pytest.param(None, None, id='None', marks=pytest.mark.xfail), # No return value, forbidden
#         pytest.param({}, {}, id='Empty dict', marks=pytest.mark.xfail), # empty dict, same as None
#         pytest.param({'a': UInt8()}, UInt8(), id='UInt8'),
#         pytest.param({'a': UInt8(bit_size=7)}, UInt8(), id='UInt8[7bit]'),
#         pytest.param({'a': UInt16()}, UInt16(), id= "UInt16"),
#         pytest.param({'a': UInt16(bit_size=12)}, UInt16(), id= "UInt16[12bit]"),
#         pytest.param({'a': UInt32()}, UInt32(), id= "UInt32"),
#         pytest.param({'a': UInt32(bit_size=31)}, UInt32(), id= "UInt32[31bit]"),
#         pytest.param({'a': SInt8()}, SInt8(), id= "SInt8"),
#         pytest.param({'a': SInt8(bit_size=7)}, SInt8(), id= "SInt8"),
#         pytest.param({'a': SInt16()}, SInt16(), id= "SInt16"),
#         pytest.param({'a': SInt16(bit_size=12)}, SInt16(), id= "SInt16"),
#         pytest.param({'a': SInt32()}, SInt32(), id= "SInt32"),
#         pytest.param({'a': SInt32(bit_size=31)}, SInt32(), id= "SInt32"),
#         pytest.param({'a': Struct(members={'b': UInt8()})}, Struct(members={'b': UInt8()}), id= "Struct"),
#         pytest.param({'a': FixedLengthArray(element_type=UInt8(), length=2)}, FixedLengthArray(element_type=UInt8(), length=2), id= "Array"),
#         pytest.param({'a': None}, None, id= "Invalid dict containing None", marks=pytest.mark.xfail),
#         pytest.param(10, None, id= "Invalid input int", marks=pytest.mark.xfail),
#     ]
# )
# class TestRequestAndResponseMethod:
#     def test_fire_forget_method_input_params(self, input_params, output_params):
#         """we just try to parse the Method to see how it handles our input"""
#         RequestResponseMethod(
#             name='r&r',
#             method_id=0x123,
#             input_parameters=input_params,
#             output_parameters=output_params
#         )

#     def test_fire_forget_method_from_yaml_matches_constructed(self, input_params, output_params):
#         f = RequestResponseMethod(
#             name='r&r',
#             method_id=0x123,
#             input_parameters=input_params,
#             output_parameters=output_params
#         )
#         yaml_representation = pydantic_yaml.to_yaml_str(f)
#         from_yaml = pydantic_yaml.parse_yaml_raw_as(RequestResponseMethod, yaml_representation)
#         assert from_yaml.model_dump() == f.model_dump()