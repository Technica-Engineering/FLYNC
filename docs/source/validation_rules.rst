s==================
Validation Rules
==================



***********
General
***********

- No 2 ECUs can have the same name. Same goes for controllers,switches, ECU Ports.

- No name should have special characters or extra spaces.

- VLAN IDs defined in any controller, switch should be a valid integer between 0 and 4095.

- IP addresses defined in any controller, switch should be valid ipv4 or ipv6 address

***********
Topology
***********

- In internal topology, for every connection 'ecu_port_to_switch_port' defined, there should be an ecu port and a switch port by the same name that exists in that ECU.

- In internal topology, for every connection 'switch_port_to_controller_interface' defined, there should be a switch port and a controller interface by the same name that exists in that ECU.

- In internal topology, for every connection 'switch_port_to_switch_port' defined, both the switch ports should exists in a switch in that ECU.

- In internal topology, for every connection 'controller_interface_to_controller_interface' defined both the controller interfaces should exist in somje controller of that ECU.

- In internal topology, for every connection 'ecu_port_to_controller_interface' defined, there should be an ecu port and a controller interface by the same name that exists in that ECU.

- For every connection in system topology, both the ECU ports should be defined in some ECUs of the system and both the ECU ports cannot be part of the same ECU.

- For the connection 'ecu_port_to_switch_port', if there is a MII config defined in ECU Port, there should be one defined for switch port , and one vice versa. Same goes for all other internal topology connections.

- For the connection 'ecu_port_to_switch_port', if there is a MII config defined for both the ECU port and switch port. both the components should have the same MII type, speed and opoosite MII mode. Same goes for all the other connections in internal topology.

- For system topology connections, there should be an MDI config defined for both the ECU ports. Also the MDI config of both the ports should be compatible, they should have the same MII mode, speed, Duplex-mode and autonegotiation and opposite roles(master and slave).

- For every connection defined in either internal topology or system topology, if one of the component has a PTP config, then the other component should have a PTP config as well.

- For every connection defined in either intrtnal or system topology. if one of the components have a PTP domain, then the other component shopuld have a PTP domain with the same domain ID too.

- For every connection defined in either internal or system topology, if one of the component is a timetransmitter in one PTP domain, the other component should be a timereceiver in that particular domain.




***********
QOS
***********

#############################
Rules for CBS Shaper
#############################

- Idleslope cannot be more than link speed.
- Hilimit - lolimit should be greater than max frame size.
- Hilimit should be less than (IdleSlope / LinkRate) * MaxFrameSize
- Lolimit should be greater than (sendslope / LinkRate) * MaxFrameSize

#############################
Traffic Class
#############################

- Check if internal priority value of traffic classes is defined in ingress streams.
- Check if the shaper is ATS, the instance is defined on some port on ingress.

#############################
Frame filter
#############################

- Atleast one of the field in Frame filter should be present.
- If source port is set, then protocol should also be set.
- If destination port is set, then protocol should also be set.

#############################
Policer
#############################

- For single rate two color policer, CIR should be greater than 0, CBS should be greater than 0 and CBS should be greater than max frame size
- For single rate three color policer, CIR should be greater than 0, CBS should be greater than 0, EBS should be greater than 0, EBS should be greater than CBS and CBS should be greater than max frame size
- For double rate three color policer, CIR should be greater than 0, EIR should be greater than 0, CBS should be greater than 0, EBS should be greater than 0, EBS should be greater than CBS and CBS should be greater than max frame size



***********
SomeIP
***********
- For every SOME/IP deployment in an ECU, the ip_address should be a valid IP address of a controller of that ECU.
- Every SOME/IP service used in the system should be deployed on one provider ECU and one or more consumer ECU(s).
- All the SOME/IP services used in the system should use unique identifiers to identify services and their events/field notifiers/field getters/field setters/methods/eventgroups.
- All the basic datatype restrictions shall be applied while defining input/output parameters of methods, events or fields.
- Fire and Forget Methods of a SOME/IP Service shall not have any output parameters defined.
- All Eventgroups should have atleast one event assigned to it.





