from models import MapGraph, Zone


class Viewer:
    """
    Manages the visual representation of the simulation in the terminal.
    Maps colors defined in metadata to ANSI escape codes.
    """

    ANSI_COLORS = {
        "red": "\033[91m",
        "green": "\033[92m",
        "yellow": "\033[93m",
        "blue": "\033[94m",
        "magenta": "\033[95m",
        "cyan": "\033[96m",
        "gray": "\033[90m",
        "white": "\033[97m",
        "reset": "\033[0m"
    }

    def __init__(self, graph: MapGraph) -> None:
        self.graph = graph

    def _get_color_code(self, color_name: str | None) -> str:
        """Returns the matching ANSI code, or reset if not found."""
        if not color_name:
            return self.ANSI_COLORS["reset"]
        return self.ANSI_COLORS.get(
            color_name.lower(), self.ANSI_COLORS["reset"]
        )

    def _format_zone(self, zone: Zone) -> str:
        """Formats the zone name and its occupancy with its assigned color."""
        color = self._get_color_code(zone.color)
        reset = self.ANSI_COLORS["reset"]

        # Creates a visual representation of drones, e.g.: [D D _]
        if zone.max_drones == float('inf'):
            capacity_str = f"[{zone.current_drones} drones]"
        else:
            filled = "D " * zone.current_drones
            empty = "_ " * (zone.max_drones - zone.current_drones)
            capacity_str = f"[{filled}{empty}]".replace(" ]", "]")

        return f"{color}{zone.name} {capacity_str}{reset}"

    def display_turn_header(self, turn_count: int) -> None:
        """Prints a turn separator."""
        cyan = self.ANSI_COLORS["cyan"]
        reset = self.ANSI_COLORS["reset"]
        print(f"\n{cyan}=== Turn {turn_count} ==={reset}")

    def display_movements(self, turn_output: list[str]) -> None:
        """
        Prints the official movement line required by the subject.
        Keeps standard output intact.
        """
        if turn_output:
            print(" ".join(turn_output))
        else:
            gray = self.ANSI_COLORS["gray"]
            reset = self.ANSI_COLORS["reset"]
            print(f"{gray}(No movements){reset}")

    def display_network_state(self) -> None:
        """
        Prints the current state of all relevant zones.
        """
        gray = self.ANSI_COLORS["gray"]
        reset = self.ANSI_COLORS["reset"]
        print(f"{gray}Network State:{reset}")

        # Display Start Hub
        if self.graph.start_hub:
            print(f"  Origin:      {self._format_zone(self.graph.start_hub)}")

        # Display Occupied Intermediate Zones
        occupied_zones = [
            z for z in self.graph.zones.values()
            if z.current_drones > 0
            and z not in (self.graph.start_hub, self.graph.end_hub)
        ]
        if occupied_zones:
            print("  In transit:  ", end="")
            print(" | ".join(self._format_zone(z) for z in occupied_zones))

        # Display End Hub
        if self.graph.end_hub:
            print(f"  Destination: {self._format_zone(self.graph.end_hub)}")
