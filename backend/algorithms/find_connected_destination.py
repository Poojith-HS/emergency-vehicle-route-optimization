from pathlib import Path
import sys
import math
import networkx as nx
import osmnx as ox

backend_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_path))

graph_path = backend_path.parent / "datasets" / "bengaluru_roads.graphml"
G = ox.load_graphml(graph_path)

destination_lat = 12.8399
destination_lon = 77.6770

print("=" * 65)
print("SEARCHING FOR A CONNECTED DESTINATION ROAD NODE")
print("=" * 65)

print("\n1. Finding the largest strongly connected component...")
largest_component = max(nx.strongly_connected_components(G), key=len)

print("Largest component nodes:", len(largest_component))

print("\n2. Searching for the closest nodes in that component...")

candidates = []

for node in largest_component:
    data = G.nodes[node]
    lat = float(data["y"])
    lon = float(data["x"])

    lat1 = math.radians(destination_lat)
    lat2 = math.radians(lat)
    delta_lat = lat2 - lat1
    delta_lon = math.radians(lon - destination_lon)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )

    distance = 6371000 * 2 * math.asin(math.sqrt(a))
    candidates.append((distance, node, lat, lon))

candidates.sort(key=lambda item: item[0])

print("\n3. Ten closest connected nodes to the requested destination:")

for rank, (distance, node, lat, lon) in enumerate(candidates[:10], start=1):
    print({
        "rank": rank,
        "node": node,
        "distance_metres": round(distance, 1),
        "latitude": lat,
        "longitude": lon,
        "incoming_edges": G.in_degree(node),
        "outgoing_edges": G.out_degree(node)
    })

print("\n" + "=" * 65)
print("CONNECTED DESTINATION SEARCH COMPLETED")
print("=" * 65)
