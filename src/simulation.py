
import sys
from models import Connection, Drone, MapGraph, Zone
from viewer import Viewer


class Simulation:
    """
    Simulation engine: coordinates turns, capacities, and simultaneous moves.
    """
    def __init__(self, graph: MapGraph, routes: dict[str, list[Zone]]) -> None:
        self.graph = graph
        self.routes = routes
        self.drones: list[Drone] = []
        self.turn_count = 0
        self.viewer = Viewer(graph)

        # Initialize drones at the start_hub
        for drone_id, path in self.routes.items():
            if not graph.start_hub:
                continue
            # Remove start_hub from pending path since drones start there
            pending_path = (
                path[1:] if path and path[0] == graph.start_hub else path
            )
            drone = Drone(
                drone_id=drone_id,
                current_zone=graph.start_hub,
                path=pending_path
            )
            self.drones.append(drone)
            graph.start_hub.current_drones += 1

    def is_finished(self) -> bool:
        """Checks if all drones have reached the destination."""
        for drone in self.drones:
            if drone.current_zone != self.graph.end_hub:
                return False
        return True

    def _find_connection(self, zone1: Zone, zone2: Zone) -> Connection | None:
        """Finds the direct connection between two zones."""
        for conn in self.graph.connections:
            if (
                (conn.zone1 == zone1 and conn.zone2 == zone2)
                or (conn.zone1 == zone2 and conn.zone2 == zone1)
            ):
                return conn
        return None

    def run(self) -> None:
        """Runs the main turn loop until all drones reach the end."""
        self.viewer.display_turn_header(0)
        self.viewer.display_network_state()

        while not self.is_finished():
            self.turn_count += 1
            turn_output: list[str] = []
            moves_to_execute: list[tuple[Drone, Zone, Connection, bool]] = []

            # Track reservations made during this turn
            planned_entries: dict[str, int] = {}
            planned_exits: dict[str, int] = {}
            planned_link_usage: dict[int, int] = {}

            for drone in self.drones:
                if drone.current_zone == self.graph.end_hub:
                    continue

                # 1. Drones finishing or continuing restricted transit
                if drone.turns_remaining > 0:
                    drone.turns_remaining -= 1
                    if drone.turns_remaining == 0 and drone.in_transit_on:
                        target_zone = drone.path.pop(0)
                        z_name = target_zone.name
                        planned_entries[z_name] = (
                            planned_entries.get(z_name, 0) + 1
                        )
                        moves_to_execute.append(
                            (drone, target_zone, drone.in_transit_on, True)
                        )
                    elif drone.in_transit_on:
                        c_id = id(drone.in_transit_on)
                        planned_link_usage[c_id] = (
                            planned_link_usage.get(c_id, 0) + 1
                        )
                        turn_output.append(f"{drone.drone_id}-connection")
                    continue

                if not drone.path:
                    continue

                target_zone = drone.path[0]
                conn = self._find_connection(drone.current_zone, target_zone)
                if not conn:
                    continue

                # Effective occupancy = current - leaving + entering
                t_name = target_zone.name
                projected_drones = (
                    target_zone.current_drones
                    - planned_exits.get(t_name, 0)
                    + planned_entries.get(t_name, 0)
                )
                link_used = planned_link_usage.get(id(conn), 0)

                if (
                    projected_drones >= target_zone.max_drones
                    or link_used >= conn.max_link_capacity
                ):
                    continue  # Wait this turn

                # Reserve exit from current zone and usage of connection
                cur_name = drone.current_zone.name
                planned_exits[cur_name] = planned_exits.get(cur_name, 0) + 1
                planned_link_usage[id(conn)] = link_used + 1

                if target_zone.zone_type == "restricted":
                    drone.in_transit_on = conn
                    drone.turns_remaining = 1
                    conn.drones_in_transit += 1
                    drone.current_zone.current_drones -= 1
                    turn_output.append(f"{drone.drone_id}-connection")
                else:
                    planned_entries[t_name] = (
                        planned_entries.get(t_name, 0) + 1
                    )
                    moves_to_execute.append((drone, target_zone, conn, False))

            # Execute planned moves
            for drone, target_zone, conn, was_transit in moves_to_execute:
                if not was_transit:
                    drone.current_zone.current_drones -= 1
                    drone.path.pop(0)
                else:
                    conn.drones_in_transit -= 1
                    drone.in_transit_on = None

                drone.current_zone = target_zone
                target_zone.current_drones += 1
                turn_output.append(f"{drone.drone_id}-{target_zone.name}")

            self.viewer.display_turn_header(self.turn_count)
            if turn_output:
                self.viewer.display_movements(turn_output)
                self.viewer.display_network_state()
            else:
                print(
                    "SIMULATION ERROR: Traffic deadlocked due to capacity.",
                    file=sys.stderr
                )
                sys.exit(1)
