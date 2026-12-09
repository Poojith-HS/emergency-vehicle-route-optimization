from pathlib import Path
import geopandas as gpd
import osmnx as ox
from pyrosm import OSM

print("=" * 65)
print("BENGALURU CITY ROAD EXTRACTION")
print("=" * 65)

root = Path(__file__).resolve().parents[2]

pbf_path = root / "datasets" / "india-261129.osm.pbf"
boundary_path = root / "datasets" / "bengaluru_boundary.geojson"
output_path = root / "datasets" / "bengaluru_roads.graphml"

if not pbf_path.exists():
    raise FileNotFoundError(f"India PBF file not found: {pbf_path}")

if not boundary_path.exists():
    raise FileNotFoundError("Bengaluru boundary file not found.")

print("\n1. Loading Bengaluru boundary...")
boundary = gpd.read_file(boundary_path).to_crs("EPSG:4326")
polygon = boundary.geometry.union_all()

print("Boundary loaded successfully.")
print("Boundary geometry:", polygon.geom_type)

print("\n2. Opening India OSM file...")
print("File:", pbf_path.name)
print("Using out-of-core processing to reduce RAM usage.")
print("Temporary files are configured on D: drive.")

osm = OSM(
    str(pbf_path),
    bounding_box=polygon,
    keep_metadata=False,
    engine="out_of_core",
    workers=1
)

print("\n3. Extracting drivable roads in Bengaluru...")
print("Please wait. Processing may take some time.")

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

print("\n5. Converting roads into a NetworkX graph...")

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
    raise RuntimeError("The generated road graph is empty.")

print("\n6. Saving Bengaluru road network...")
ox.save_graphml(G, filepath=output_path)

print("\n" + "=" * 65)
print("BENGALURU ROAD NETWORK EXTRACTED SUCCESSFULLY!")
print("=" * 65)
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
print("Directed graph:", G.is_directed())
print("Output:", output_path)
print("File size (MB):", round(output_path.stat().st_size / (1024 * 1024), 2))
