from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Zone:
    """
        Represents a node in the graph (start_hub, end_hub, or a regular hub).
    """
    name: str
    x: int
    y: int
    zone_type: str = "normal"  # normal, restricted, priority, blocked
    color: Optional[str] = None
    max_drones: int = 1

    # State control during simulation
    current_drones: int = 0

    def is_full(self) -> bool:
        """Checks whether the zone has reached its maximum capacity."""
        return self.current_drones >= self.max_drones


@dataclass
class Connection:
    """
    Represents a bidirectional edge between two zones.
    """
    zone1: Zone
    zone2: Zone
    max_link_capacity: int = 1

    # Traffic control in progress (useful for restricted zones)
    drones_in_transit: int = 0

    def get_opposite_zone(self, from_zone: Zone) -> Zone:
        """Returns the destination zone given the origin zone."""
        if from_zone == self.zone1:
            return self.zone2
        if from_zone == self.zone2:
            return self.zone1
        raise ValueError(
            f"The zone {from_zone.name} does not belong to this connection."
        )


@dataclass
class Drone:
    """
    It represents a drone navigating through the network.
    """
    drone_id: str
    current_zone: Zone

    # The drone may be in transit (on a connection), awaiting its next turn
    in_transit_on: Optional[Connection] = None
    turns_remaining: int = 0

    # Planned route
    path: list[Zone] = field(default_factory=list)


class MapGraph:
    """
    Controls the entire map structure (nodes and edges).
    """
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self.start_hub: Optional[Zone] = None
        self.end_hub: Optional[Zone] = None
        self.nb_drones: int = 0

    def add_zone(self, zone: Zone) -> None:
        self.zones[zone.name] = zone

    def add_connection(self, connection: Connection) -> None:
        self.connections.append(connection)
