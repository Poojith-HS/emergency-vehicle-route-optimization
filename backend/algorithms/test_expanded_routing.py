from pathlib import Path
import sys
import osmnx as ox

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))

from algorithms.routing import prepare_graph, get_shortest_path, get_route_details

graph_path = backend.parent / "datasets" / "bengaluru_roads_expanded.graphml"

print("=" * 60)
print("MAJESTIC TO ELECTRONIC CITY - ROUTE COMPARISON")
print("=" * 60)

G = ox.load_graphml(graph_path)
prepare_graph(G)

origin = (12.9767, 77.5713)
destination = (12.8399, 77.6770)

source = ox.nearest_nodes(G, origin[1], origin[0])
target = ox.nearest_nodes(G, destination[1], destination[0])

for algorithm in ["dijkstra", "astar"]:
    path = get_shortest_path(G, source, target, algorithm)
    details = get_route_details(G, path, algorithm)

    print(f"\n{algorithm.upper()} RESULTS")
    print("-" * 40)
    print("Route nodes:", details["number_of_nodes"])
    print("Distance:", details["distance_kilometres"], "km")
    print("Estimated travel time:",
          details["estimated_travel_time_minutes"], "minutes")
    print("Road types:", ", ".join(details["road_classes"]))

print("\n" + "=" * 60)
print("BOTH ROUTING ALGORITHMS COMPLETED SUCCESSFULLY!")
print("=" * 60)
