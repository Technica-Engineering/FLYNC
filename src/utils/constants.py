from enum import Enum


class Colors(Enum):
    RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
    YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
    GREEN = "\033[92m"  # bright green
    ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
    RESET = "\033[0m"  # reset to default terminal colour
