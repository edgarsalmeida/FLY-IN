from collections import deque
from models import MapGraph, Zone


class PathfinderError(Exception):
    """Exception for routing logic issues."""
    pass


class Pathfinder:
    """
    Analyzes the topology and distributes drones across the best routes
    to minimize total time at capacity bottlenecks.
    """
    def __init__(self, graph: MapGraph) -> None:
        self.graph = graph

    def _get_tactical_cost(self, zone: Zone) -> float:
        """
        Assigns weights based on simulation rules.
        """
        if zone.zone_type == "priority":
            return 0.5  # Forces tie-breaking in favor of priority zones
        if zone.zone_type == "restricted":
            return 2.0  # Costs 2 turns to traverse
        return 1.0

    def discover_paths(self) -> list[list[Zone]]:
        """
        Uses BFS to find paths from start_hub to end_hub.
        Ignores blocked zones and avoids cycles in the same path.
        """
        if not self.graph.start_hub or not self.graph.end_hub:
            return []

        valid_paths: list[list[Zone]] = []
        # Queue stores the path traversed so far
        queue: deque[list[Zone]] = deque([[self.graph.start_hub]])

        while queue:
            path = queue.popleft()
            current = path[-1]

            if current == self.graph.end_hub:
                valid_paths.append(path)
                # Safety limit to prevent memory overflow on complex maps
                if len(valid_paths) > 20:
                    break
                continue

            for conn in self.graph.connections:
                if current in (conn.zone1, conn.zone2):
                    neighbor = conn.get_opposite_zone(current)

                    if neighbor.zone_type == "blocked":
                        continue

                    if neighbor not in path:
                        new_path = list(path)
                        new_path.append(neighbor)
                        queue.append(new_path)

        # Sorts paths by total tactical cost
        valid_paths.sort(
            key=lambda p: sum(self._get_tactical_cost(z) for z in p)
        )
        return valid_paths

    def calculate_routes(self) -> dict[str, list[Zone]]:
        """
        Distributes drones across the discovered paths.
        Returns a dictionary: { 'D1': [ZoneA, ZoneB, ...], ... }
        """
        paths = self.discover_paths()
        if not paths:
            raise PathfinderError(
                "Disconnected graph: No valid path found."
            )

        routes: dict[str, list[Zone]] = {}
        # Simple round-robin distribution across the best paths
        # (For the Challenger Map, this balancing logic will need improvement)
        for i in range(1, self.graph.nb_drones + 1):
            drone_id = f"D{i}"
            chosen_path = paths[i % len(paths)]
            routes[drone_id] = chosen_path

        return routes
