.. _fdn:
***********
flync_4_fdn
***********
FDN (Flexible Digital Network) is the name for a bundled set of communication technologies that run over automotive Ethernet.

It is designed to be flexible, scalable and future-proof, allowing the vehicle's electronic domains to exchange data through a common Ethernet backbone.
The approach reuses the standard AUTOSAR nPDU concept: legacy bus messages (CAN, CAN-FD, FlexRay, etc.) from a given zone are packaged into an Ethernet container and forwarded to the other zones and the high-performance compute (HPC).

.. note::
    FDN is targeted at command-&-control interzonal traffic (e.g., vehicle-wide control signals), not at high-bandwidth streams such as video or audio.

Communication Gateway
#####################

.. autoclass:: flync.model.flync_4_fdn.comm_gateway.Can2EthGatewayEntry
.. autoclass:: flync.model.flync_4_fdn.comm_gateway.Eth2CanGatewayEntry
