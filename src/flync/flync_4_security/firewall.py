import pydantic
from pydantic import Field

from ipaddress import IPv4Address, IPv6Address
from flync.base_model import FlyncBaseModel
from flync.flync_4_tsn.qos import FrameFilter
from typing import List, Literal, Any


class FirewallRule(FlyncBaseModel):
    """
    Defines a single firewall rule for matching and handling frames.

    **Parameters**:
        - **name** (str): A unique name identifying the rule.
        - **action** (Literal['reject', 'accept', 'drop']): The action to take when the pattern matches. Can be one of: `'reject'`, `'accept'`, or `'drop'`.
        - **pattern** (FrameFilter): The filter pattern used to match frames for this rule.
    """
    model_config = {
        "extra": "forbid" 
    }
    name: str
    action: Literal['reject', 'accept', 'drop'] = pydantic.Field(default=None)
    pattern: FrameFilter



class Firewall(FlyncBaseModel):
    """
    Represents a set of firewall rules with a default action.

    **Parameters**:
        - **default_action** (Literal['reject', 'accept', 'drop']): The action to apply to packets that do not match any rule. Can be one of: `'reject'`, `'accept'`, or `'drop'`.
        - **rules** (List[FirewallRule]): A list of `FirewallRule` objects that define matching conditions and actions.
    """
    model_config = {
        "extra": "forbid" 
    }
    default_action: Literal['reject', 'accept', 'drop'] = pydantic.Field(default=None)
    input_rules: List[FirewallRule] = pydantic.Field([])
    output_rules: List[FirewallRule] = pydantic.Field([])
    forward_rules: List[FirewallRule] = pydantic.Field([])
    
    def validate(self,interface,controller):
        """
        Validate the Firewall config
        """
        filter_list = []
        #verify input rules
        for rule in self.input_rules:
            pattern = rule.pattern
            if pattern.src_mac is None and pattern.dst_mac is None and pattern.vlan_tagged is None and pattern.vlanid is None and pattern.pcp is None and pattern.src_ipv4 is None and \
                            pattern.src_ipv6 is None and pattern.dst_ipv4 is None and pattern.dst_ipv6 is None and pattern.protocol is None and pattern.src_port is None and pattern.dst_port is None:
                                raise ValueError(f"At least one of the field in pattern of firewall rule should be present. Interface {interface.name} of controller {controller.name}")
            if pattern in filter_list:
                raise ValueError(f"Two or more rules cannot be the same. Interface {interface.name} of controller {controller.name}")
            filter_list.append(pattern)
            
            if pattern.dst_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both dst ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.src_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and src ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv6 is not None and pattern.dst_ipv4 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv6 and dst ipv4 set. Interface {interface.name} of controller {controller.name}")
        
        filter_list = []
        #verify forward rules
        for rule in self.forward_rules:
            pattern = rule.pattern
            if pattern.src_mac is None and pattern.dst_mac is None and pattern.vlan_tagged is None and pattern.vlanid is None and pattern.pcp is None and pattern.src_ipv4 is None and \
                            pattern.src_ipv6 is None and pattern.dst_ipv4 is None and pattern.dst_ipv6 is None and pattern.protocol is None and pattern.src_port is None and pattern.dst_port is None:
                                raise ValueError(f"At least one of the field in pattern of firewall rule should be present. Interface {interface.name} of controller {controller.name}")
            if pattern in filter_list:
                raise ValueError(f"Two or more rules cannot be the same. Interface {interface.name} of controller {controller.name}")
            filter_list.append(pattern)
            
            
            if pattern.dst_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both dst ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.src_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and src ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv6 is not None and pattern.dst_ipv4 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv6 and dst ipv4 set. Interface {interface.name} of controller {controller.name}")
            
        filter_list = []
        
        #verify output rules
        for rule in self.output_rules:
            pattern = rule.pattern
            if pattern.src_mac is None and pattern.dst_mac is None and pattern.vlan_tagged is None and pattern.vlanid is None and pattern.pcp is None and pattern.src_ipv4 is None and \
                            pattern.src_ipv6 is None and pattern.dst_ipv4 is None and pattern.dst_ipv6 is None and pattern.protocol is None and pattern.src_port is None and pattern.dst_port is None:
                                raise ValueError(f"At least one of the field in pattern of firewall rule should be present. Interface {interface.name} of controller {controller.name}")
            if pattern in filter_list:
                raise ValueError(f"Two or more rules cannot be the same. Interface {interface.name} of controller {controller.name}")
            filter_list.append(pattern)
            
            
            if pattern.dst_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both dst ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.src_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and src ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv4 is not None and pattern.dst_ipv6 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv4 and dst ipv6 set. Interface {interface.name} of controller {controller.name}")
            if pattern.src_ipv6 is not None and pattern.dst_ipv4 is not None:
                raise ValueError(f"Firewall rule cannot have both src ipv6 and dst ipv4 set. Interface {interface.name} of controller {controller.name}")
            