from pathlib import Path
import sys
import time
import osmnx as ox

# Add the backend folder to Python's import path.
backend_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_path))

from algorithms.routing import prepare_graph, find_route

# The datasets folder is alongside backend, not inside it.
project_root = backend_path.parent
graph_path = project_root / "datasets" / "bengaluru_roads.graphml"

print("=" * 60)
print("BENGALURU ROUTING ALGORITHM TEST")
print("=" * 60)

print("\n1. Loading road graph...")
G = ox.load_graphml(graph_path)

print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())

print("\n2. Preparing travel-time weights...")
start = time.perf_counter()
prepare_graph(G)
print("Preparation time:", round(time.perf_counter() - start, 2), "seconds")
print("Maximum speed (m/s):", round(G.graph["maximum_speed_mps"], 2))

origin = (12.9767, 77.5713)       # Majestic
destination = (12.8399, 77.6770) # Electronic City

results = {}

for algorithm in ["dijkstra", "astar"]:
    print(f"\n3. Testing {algorithm.upper()}...")

    start = time.perf_counter()

    result = find_route(
        G,
        origin,
        destination,
        algorithm=algorithm
    )

    elapsed = time.perf_counter() - start
    results[algorithm] = result

    print("Route nodes:", result["number_of_nodes"])
    print("Distance (km):", result["distance_kilometres"])
    print("Estimated time (minutes):", result["estimated_travel_time_minutes"])
    print("Execution time (seconds):", round(elapsed, 3))

print("\n4. Comparing algorithms...")

dijkstra = results["dijkstra"]
astar = results["astar"]

print("Dijkstra estimated time:",
      dijkstra["estimated_travel_time_minutes"], "minutes")

print("A* estimated time:",
      astar["estimated_travel_time_minutes"], "minutes")

difference = abs(
    dijkstra["estimated_travel_time_seconds"]
    - astar["estimated_travel_time_seconds"]
)

print("Travel-time difference (seconds):", round(difference, 4))

if difference > 0.01:
    raise RuntimeError(
        "Dijkstra and A* returned different travel-time costs."
    )

print("\n" + "=" * 60)
print("BENGALURU ROUTING TEST COMPLETED SUCCESSFULLY!")
print("=" * 60)
