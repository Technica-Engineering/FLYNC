import typing
import pydantic

class Topology(pydantic.BaseModel):
    type: typing.Literal['Topology'] = 'Topology'
    coupling_cfg: typing.List[typing.Tuple["str", "str"]] = pydantic.Field(alias='coupling')

    @pydantic.field_validator('coupling_cfg', mode='after')
    @classmethod
    def validate_coupling(cls, val):
        for e in val:
            for k in e:
                if k not in Port._INSTANCES:
                    raise ValueError(f'Port {k} is not defined')
        return val

    @pydantic.computed_field
    @property
    def coupling(self) -> typing.List[typing.Tuple["Port", "Port"]]:
        return [(Port._INSTANCES[k1], Port._INSTANCES[k2]) for k1, k2 in self.coupling_cfg]

class Controller(pydantic.BaseModel):
    type: typing.Literal['Controller'] = 'Controller'
    a: int
    model_config = pydantic.ConfigDict(extra='forbid')

class Port(pydantic.BaseModel):
    _INSTANCES: typing.ClassVar[typing.Dict[str, "Port"]] = pydantic.PrivateAttr(default={})
    _FOLDER_NAME: typing.ClassVar[str] = 'ports'
    type: typing.Literal['Port'] = 'Port'
    name: str
    model_config = pydantic.ConfigDict(extra='forbid')

    def model_post_init(self, __context):
        Port._INSTANCES[self.name] = self
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)

class SomeipService(pydantic.BaseModel):
    _INSTANCES: typing.ClassVar[typing.Dict[typing.Tuple[int, int, int], "SomeipService"]] = pydantic.PrivateAttr(default={})

yaml_1 = "a: 1"
yaml_2 = "b: 1"

STORAGE: typing.Dict = {}
class FlyncDocument(pydantic.RootModel):
    # 1 document
    root: typing.Union[Controller, Port, Topology]

import os
import pydantic_yaml
class Flync(pydantic.BaseModel):
    # full parsed folder
    @classmethod
    def parse_whole_folder(cls, p):
        Port.parse_folder(p)
        Topology.parse_folder()
        p1 = pydantic_yaml.parse_yaml_file_as(Port, os.path.join(p, 'port_1.yml'))
        p2 = pydantic_yaml.parse_yaml_file_as(Port, os.path.join(p, 'port_2.yml'))
        top = pydantic_yaml.parse_yaml_file_as(Topology, os.path.join(p, 'top.yml'))
        print(p1, p2, top.coupling)
Flync.parse_whole_folder(os.path.expanduser('~/flync/examples'))