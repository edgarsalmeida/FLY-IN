import re
from typing import Dict
from models import Zone, Connection, MapGraph


class ParserError(Exception):
    """Custom exception for map syntax errors."""
    pass


class MapParser:
    """
    Parses map text files and builds a MapGraph.
    """

    VALID_ZONE_TYPES = {"normal", "blocked", "restricted", "priority"}

    def __init__(self, filepath: str) -> None:
        self.filepath = filepath
        self.graph = MapGraph()
        self.has_start = False
        self.has_end = False

    def parse(self) -> MapGraph:
        """Reads the file, processes it line by line, and returns the graph."""
        try:
            with open(self.filepath, "r", encoding="utf-8") as file:
                lines = file.readlines()
        except FileNotFoundError:
            raise ParserError(f"File not found: {self.filepath}")

        for line_num, line in enumerate(lines, start=1):
            raw_line = line.split("#")[0].strip()
            if not raw_line:
                continue

            try:
                self._process_line(raw_line)
            except ValueError as e:
                raise ParserError(
                    f"Parsing error on line {line_num}: {e}"
                ) from e

        self._validate_final_graph()
        return self.graph

    def _process_line(self, line: str) -> None:
        """Identifies the instruction type and delegates parsing."""
        if line.startswith("nb_drones:"):
            self._parse_nb_drones(line)
        elif line.startswith(("start_hub:", "end_hub:", "hub:")):
            self._parse_zone(line)
        elif line.startswith("connection:"):
            self._parse_connection(line)
        else:
            raise ValueError(f"Unknown line syntax: '{line}'")

    def _parse_nb_drones(self, line: str) -> None:
        match = re.match(r"^nb_drones:\s+(\d+)$", line)
        if not match:
            raise ValueError(
                "Invalid value for nb_drones. Expected an integer."
            )
        nb_drones = int(match.group(1))
        if nb_drones <= 0:
            raise ValueError("nb_drones must be a positive integer.")
        self.graph.nb_drones = nb_drones

    def _parse_zone(self, line: str) -> None:
        # Regex: (type) (name) (x) (y) [optional metadata]
        pattern = (
            r"^(start_hub|end_hub|hub):\s+"
            r"([^\s\-]+)\s+(-?\d+)\s+(-?\d+)(?:\s+\[(.*?)\])?$"
        )
        match = re.match(pattern, line)
        if not match:
            raise ValueError(
                "Invalid zone syntax or name contains a dash/space."
            )

        z_type_prefix, name, x_str, y_str, meta_str = match.groups()

        if name in self.graph.zones:
            raise ValueError(f"Duplicate zone: {name}")

        meta = self._parse_metadata(meta_str)
        zone_type = meta.get("zone", "normal")

        if zone_type not in self.VALID_ZONE_TYPES:
            raise ValueError(f"Invalid zone type: {zone_type}")

        max_drones = int(meta.get("max_drones", "1"))
        if max_drones <= 0:
            raise ValueError("max_drones must be a positive integer.")

        zone = Zone(
            name=name,
            x=int(x_str),
            y=int(y_str),
            zone_type=zone_type,
            color=meta.get("color"),
            max_drones=max_drones
        )

        self.graph.add_zone(zone)

        # Subject rule: start and end hubs have no capacity limit
        if z_type_prefix == "start_hub":
            if self.has_start:
                raise ValueError("Multiple start_hub zones defined.")
            self.has_start = True
            zone.max_drones = float('inf')  # type: ignore
            self.graph.start_hub = zone
        elif z_type_prefix == "end_hub":
            if self.has_end:
                raise ValueError("Multiple end_hub zones defined.")
            self.has_end = True
            zone.max_drones = float('inf')  # type: ignore
            self.graph.end_hub = zone

    def _parse_connection(self, line: str) -> None:
        # Regex: connection: zone1-zone2 [optional metadata]
        pattern = r"^connection:\s+([^\s\-]+)-([^\s\-]+)(?:\s+\[(.*?)\])?$"
        match = re.match(pattern, line)
        if not match:
            raise ValueError("Invalid connection syntax.")

        z1_name, z2_name, meta_str = match.groups()

        if z1_name not in self.graph.zones or z2_name not in self.graph.zones:
            raise ValueError("Connection references non-existent zone(s).")

        meta = self._parse_metadata(meta_str)
        capacity = int(meta.get("max_link_capacity", "1"))
        if capacity <= 0:
            raise ValueError("max_link_capacity must be a positive integer.")

        # Check for duplicate connections (A-B or B-A)
        for conn in self.graph.connections:
            c1, c2 = conn.zone1.name, conn.zone2.name
            if (
                (c1 == z1_name and c2 == z2_name)
                or (c1 == z2_name and c2 == z1_name)
            ):
                raise ValueError(
                    f"Duplicate connection between {z1_name} and {z2_name}."
                )

        new_connection = Connection(
            zone1=self.graph.zones[z1_name],
            zone2=self.graph.zones[z2_name],
            max_link_capacity=capacity
        )
        self.graph.add_connection(new_connection)

    def _parse_metadata(self, meta_str: str | None) -> Dict[str, str]:
        """Converts the string '[key=value key2=value2]' into a dictionary."""
        meta_dict: Dict[str, str] = {}
        if not meta_str:
            return meta_dict

        tokens = meta_str.split()
        for token in tokens:
            if "=" not in token:
                raise ValueError(f"Malformed metadata: '{token}'")
            key, val = token.split("=", 1)
            meta_dict[key] = val
        return meta_dict

    def _validate_final_graph(self) -> None:
        """Checks mandatory requirements after reading the entire file."""
        if self.graph.nb_drones <= 0:
            raise ParserError(
                "The file must specify nb_drones at the beginning."
            )
        if not self.has_start:
            raise ParserError("The map does not have a start_hub defined.")
        if not self.has_end:
            raise ParserError("The map does not have an end_hub defined.")
