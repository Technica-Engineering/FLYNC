"""Defines the socket container model in an ECU."""

from typing import Annotated, Iterator, List, Optional, TypeVar

from pydantic import AfterValidator, BeforeValidator, Field

from flync.core.annotations import Implied, ImpliedStrategy
from flync.core.base_models import FLYNCBaseModel
from flync.core.validators.address import validate_vlan_id
from flync.core.validators.generic import validate_list_items_and_remove

from .sockets import SocketTCP, SocketUDP

_T_Deployment = TypeVar("_T_Deployment")


class SocketContainer(FLYNCBaseModel):
    """
    Represents a socket container for the ecu.

    Parameters
    ----------
    name : str
        Name of the socket container, implied from the filename on disk.

    vlan_id : int, optional
        ID of the virtual interface. Use ``None`` for an untagged container.

    sockets : list of :class:`~flync.model.flync_4_ecu.sockets.SocketTCP` or \
    :class:`~flync.model.flync_4_ecu.sockets.SocketUDP`
        Assigned TCP and UDP socket endpoints.
    """

    name: Annotated[str, Implied(strategy=ImpliedStrategy.FILE_NAME)] = Field()
    vlan_id: Annotated[Optional[int], AfterValidator(validate_vlan_id)] = Field(default=0)
    sockets: Annotated[
        Optional[
            List[
                Annotated[
                    SocketTCP | SocketUDP,
                    Field(discriminator="protocol"),
                ]
            ]
        ],
        BeforeValidator(
            validate_list_items_and_remove(
                "socket",
                Annotated[
                    SocketTCP | SocketUDP,
                    Field(discriminator="protocol"),
                ],
                severity="minor",
            )
        ),
    ] = Field(default_factory=list)

    def iter_deployments_of_type(self, deployment_type: type[_T_Deployment]) -> Iterator[tuple[SocketTCP | SocketUDP, _T_Deployment]]:
        """Yield sockets paired with deployments matching the requested type."""
        for socket in self.sockets or []:
            for deployment_union in socket.deployments or []:
                deployment = deployment_union.root
                if isinstance(deployment, deployment_type):
                    yield socket, deployment
