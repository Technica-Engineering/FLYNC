import pydantic_mermaid

import flync
from pydantic_mermaid.models import Relations
from flync.flync_4_ecu import *
from flync.flync_4_someip import *
from flync.flync_4_security import *
from flync.flync_4_topology import *
from flync.flync_4_tsn import *

generator = pydantic_mermaid.MermaidGenerator(flync)
generator.generate_allow_list('', Relations.Both)
deps = generator.generate_chart()[len('```mermaid\n'):-4]
print(deps)

with open("deps.mmd", "w") as f:
    f.write(deps)
