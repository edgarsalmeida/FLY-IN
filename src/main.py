import sys
from parser import MapParser, ParserError
from pathfinder import Pathfinder, PathfinderError
from simulation import Simulation


def main() -> None:
    # The Makefile run rule passes the configuration file as an argument
    if len(sys.argv) != 2:
        print(
            "Usage: python3 main.py <path_to_map.txt>",
            file=sys.stderr
        )
        sys.exit(1)

    map_file = sys.argv[1]

    try:
        # 1. Reading and strict syntax validation
        parser = MapParser(map_file)
        graph = parser.parse()

        # 2. Graph analysis and routing
        pathfinder = Pathfinder(graph)
        routes = pathfinder.calculate_routes()

        # 3. Simulation execution (turns and collisions)
        sim = Simulation(graph, routes)
        sim.run()

        # Temporary message to test the workflow
        if graph.start_hub:
            print(
                f"Success! {graph.nb_drones} drones waiting at "
                f"{graph.start_hub.name}."
            )

    except (ParserError, PathfinderError) as e:
        print(f"Validation Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
