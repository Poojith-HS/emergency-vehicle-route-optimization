from pathlib import Path
import geopandas as gpd
import osmnx as ox
from pyrosm import OSM

print("=" * 65)
print("EXPANDED BENGALURU ROAD NETWORK EXTRACTION")
print("=" * 65)

root = Path(__file__).resolve().parents[2]

pbf_path = root / "datasets" / "india-261129.osm.pbf"
boundary_path = root / "datasets" / "bengaluru_expanded_boundary.geojson"
output_path = root / "datasets" / "bengaluru_roads_expanded.graphml"

if not pbf_path.exists():
    raise FileNotFoundError(f"India PBF file not found: {pbf_path}")

if not boundary_path.exists():
    raise FileNotFoundError("Expanded boundary file not found.")

print("\n1. Loading expanded boundary...")
boundary = gpd.read_file(boundary_path).to_crs("EPSG:4326")
polygon = boundary.geometry.union_all()

print("Boundary loaded:", polygon.geom_type)

print("\n2. Opening India OSM file...")
print("File:", pbf_path.name)
print("Processing mode: out-of-core")
print("Workers: 1")

osm = OSM(
    str(pbf_path),
    bounding_box=polygon,
    keep_metadata=False,
    engine="out_of_core",
    workers=1
)

print("\n3. Extracting drivable roads...")
print("This may take several minutes. Please do not close this window.")

nodes, edges = osm.get_network(
    network_type="driving",
    nodes=True,
    tags_to_keep=[
        "highway",
        "name",
        "ref",
        "maxspeed",
        "lanes",
        "oneway",
        "access",
        "motor_vehicle",
        "surface",
        "bridge",
        "tunnel",
        "junction",
        "width",
        "lit"
    ]
)

if nodes.empty or edges.empty:
    raise RuntimeError("No road nodes or edges were extracted.")

print("\n4. Extraction completed.")
print("Road nodes:", len(nodes))
print("Road segments:", len(edges))

print("\nRoad classifications:")
print(edges["highway"].explode().value_counts().to_string())

print("\n5. Converting roads into NetworkX graph...")

G = osm.to_graph(
    nodes,
    edges,
    graph_type="networkx",
    network_type="driving",
    retain_all=True,
    osmnx_compatible=True,
    progress=True
)

if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
    raise RuntimeError("Generated road graph is empty.")

print("\n6. Saving expanded road graph...")
ox.save_graphml(G, filepath=output_path)

print("\n" + "=" * 65)
print("EXPANDED ROAD NETWORK EXTRACTED SUCCESSFULLY!")
print("=" * 65)
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
print("Directed:", G.is_directed())
print("Output:", output_path)
print("File size (MB):", round(output_path.stat().st_size / (1024 * 1024), 2))
