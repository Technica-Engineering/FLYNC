import pydantic
from pydantic import Field
from flync.base_model import FlyncBaseModel
from flync.flync_4_tsn.qos import FrameFilter
from typing import List, Literal, Any


class FirewallRule(FlyncBaseModel):
    """
    Defines a single firewall rule for matching and handling frames.

    Parameters:
        - name (str): A unique name identifying the rule.
        - action (Literal['reject', 'accept', 'drop']): The action to take when the pattern matches. Can be one of: `'reject'`, `'accept'`, or `'drop'`.
        - pattern (FrameFilter): The filter pattern used to match frames for this rule.
    """
    name: str
    action: Literal['reject', 'accept', 'drop'] = pydantic.Field(default=None)
    pattern: FrameFilter



class Firewall(FlyncBaseModel):
    """
    Represents a set of firewall rules with a default action.

    Parameters:
        - default_action (Literal['reject', 'accept', 'drop']): The action to apply to packets that do not match any rule. Can be one of: `'reject'`, `'accept'`, or `'drop'`.
        - rules (List[FirewallRule]): A list of `FirewallRule` objects that define matching conditions and actions.
    """
    default_action: Literal['reject', 'accept', 'drop'] = pydantic.Field(default=None)
    rules: List[FirewallRule] = pydantic.Field([])

