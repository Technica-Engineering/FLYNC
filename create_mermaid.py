import pydantic_mermaid

import flync
from pydantic_mermaid.models import Relations
from flync.flync_4_ecu import *
from flync.flync_4_security import *
import flync.flync_4_security
import flync.flync_4_security.macsec

generator = pydantic_mermaid.MermaidGenerator(flync.flync_4_security.macsec)
generator.generate_allow_list('', Relations.Inheritance)
deps = generator.generate_chart()[len('```mermaid\n'):-4]
print(deps)

with open("deps.mmd", "w") as f:
    f.write(deps)
