import pydantic_mermaid

import flync
from pydantic_mermaid.models import Relations
from flync.flync_4_ecu import *
from flync.flync_4_someip import *
import flync.flync_4_ecu
import flync.flync_4_ecu.controller
import flync.flync_4_ecu.ecu
import flync.flync_4_ecu.internal_topology
import flync.flync_4_ecu.port
import flync.flync_4_ecu.switch
import flync.flync_4_someip
import flync.flync_4_topology
import flync.flync_4_topology.system_topology
import flync.flync_4_tsn.qos
import flync.flync_model
import flync.flync_4_tsn

generator = pydantic_mermaid.MermaidGenerator(flync)
generator.generate_allow_list('', Relations.Inheritance)
deps = generator.generate_chart()[len('```mermaid\n'):-4]
print(deps)

with open("deps.mmd", "w") as f:
    f.write(deps)
