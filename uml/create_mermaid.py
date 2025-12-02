import pydantic_mermaid

import flync
from pydantic_mermaid.models import Relations
from flync.flync_4_ecu import *
import flync.flync_4_ecu
import flync.flync_4_security
import flync.flync_4_security.macsec
from flync.flync_4_someip import *
from flync.flync_4_security import *
import flync.flync_4_someip
from flync.flync_4_topology import *
import flync.flync_4_signal
import flync.flync_4_topology
import flync.flync_4_topology.system_topology
from flync.flync_4_tsn import *
import flync.flync_4_tsn
import flync.flync_4_tsn.timesync
import flync.flync_4_security.firewall

generator = pydantic_mermaid.MermaidGenerator(flync.flync_model)
generator.generate_allow_list("", Relations.Both)
deps = generator.generate_chart()[len("```mermaid\n") : -4]
print(deps)

with open("deps.mmd", "w") as f:
    f.write(deps)
