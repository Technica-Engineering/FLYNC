import pydantic_mermaid

import flync
import flync.model
from pydantic_mermaid.models import Relations
from flync.model.flync_4_ecu import *
import flync.model.flync_4_ecu
import flync.model.flync_4_security
import flync.model.flync_4_security.macsec
from flync.model.flync_4_someip import *
from flync.model.flync_4_security import *
import flync.model.flync_4_someip
from flync.model.flync_4_topology import *
import flync.model.flync_4_signal
import flync.model.flync_4_topology
import flync.model.flync_4_topology.system_topology
from flync.model.flync_4_tsn import *
import flync.model.flync_4_tsn
import flync.model.flync_4_tsn.timesync
import flync.model.flync_4_security.firewall

generator = pydantic_mermaid.MermaidGenerator(flync.model.flync_model)
generator.generate_allow_list("", Relations.Both)
deps = generator.generate_chart()[len("```mermaid\n") : -4]
print(deps)

with open("deps.mmd", "w") as f:
    f.write(deps)
