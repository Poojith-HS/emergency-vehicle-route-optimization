from pathlib import Path
import sys
import numpy as np
import osmnx as ox

backend_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_path))

graph_path = backend_path.parent / "datasets" / "bengaluru_roads.graphml"

G = ox.load_graphml(graph_path)

def inspect_nearest_nodes(G, latitude, longitude, label, count=15):
    node_ids = list(G.nodes())
    latitudes = np.array([float(G.nodes[n]["y"]) for n in node_ids])
    longitudes = np.array([float(G.nodes[n]["x"]) for n in node_ids])

    lat1 = np.radians(latitude)
    lat2 = np.radians(latitudes)
    delta_lat = lat2 - lat1
    delta_lon = np.radians(longitudes - longitude)

    a = (
        np.sin(delta_lat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(delta_lon / 2) ** 2
    )
    distances = 6371000 * 2 * np.arcsin(np.sqrt(a))

    nearest_indices = np.argsort(distances)[:count]

    print("\n" + "=" * 70)
    print(label)
    print("Requested coordinates:", latitude, longitude)
    print("=" * 70)

    for rank, index in enumerate(nearest_indices, start=1):
        node = node_ids[index]
        print({
            "rank": rank,
            "node": node,
            "distance_metres": round(float(distances[index]), 1),
            "latitude": latitudes[index],
            "longitude": longitudes[index],
            "incoming_edges": G.in_degree(node),
            "outgoing_edges": G.out_degree(node)
        })

    return node_ids[nearest_indices[0]]

print("Loading graph:", graph_path)

origin = (12.9767, 77.5713)
destination = (12.8399, 77.6770)

inspect_nearest_nodes(G, origin[0], origin[1], "MAJESTIC: 15 NEAREST ROAD NODES")
inspect_nearest_nodes(G, destination[0], destination[1], "ELECTRONIC CITY: 15 NEAREST ROAD NODES")

print("\n" + "=" * 70)
print("INSPECTION COMPLETED")
print("=" * 70)
