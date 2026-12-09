from pathlib import Path
import math
import geopandas as gpd
import osmnx as ox

root = Path(__file__).resolve().parents[2]

graph_path = root / "datasets" / "bengaluru_roads.graphml"
boundary_path = root / "datasets" / "bengaluru_boundary.geojson"

destination_lat = 12.8399
destination_lon = 77.6770

print("=" * 65)
print("DESTINATION AREA ROAD COVERAGE INSPECTION")
print("=" * 65)

print("\n1. Loading road graph...")
G = ox.load_graphml(graph_path)

print("Graph nodes:", G.number_of_nodes())
print("Graph edges:", G.number_of_edges())

print("\n2. Checking destination against city boundary...")
boundary = gpd.read_file(boundary_path).to_crs("EPSG:4326")
destination = gpd.GeoSeries(
    gpd.points_from_xy([destination_lon], [destination_lat]),
    crs="EPSG:4326"
).iloc[0]

print("Destination inside downloaded boundary:",
      boundary.geometry.union_all().covers(destination))

print("\n3. Checking graph coordinate bounds...")
xs = [float(data["x"]) for _, data in G.nodes(data=True)]
ys = [float(data["y"]) for _, data in G.nodes(data=True)]

print("Longitude range:", min(xs), "to", max(xs))
print("Latitude range:", min(ys), "to", max(ys))

print("\n4. Counting road nodes near destination...")

nearby = []

for node, data in G.nodes(data=True):
    lat = float(data["y"])
    lon = float(data["x"])

    lat1 = math.radians(destination_lat)
    lat2 = math.radians(lat)
    dlat = lat2 - lat1
    dlon = math.radians(lon - destination_lon)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )

    distance = 6371000 * 2 * math.asin(math.sqrt(a))
    nearby.append((distance, node, lat, lon))

for radius in [500, 1000, 2000, 3000, 4000]:
    count = sum(1 for item in nearby if item[0] <= radius)
    print(f"Nodes within {radius} metres: {count}")

print("\n5. Closest five nodes in the complete graph...")

nearby.sort(key=lambda item: item[0])

for distance, node, lat, lon in nearby[:5]:
    print({
        "node": node,
        "distance_metres": round(distance, 1),
        "latitude": lat,
        "longitude": lon,
        "incoming_edges": G.in_degree(node),
        "outgoing_edges": G.out_degree(node)
    })

print("\n" + "=" * 65)
print("ROAD COVERAGE INSPECTION COMPLETED")
print("=" * 65)
