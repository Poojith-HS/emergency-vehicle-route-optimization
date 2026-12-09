from pathlib import Path
import osmnx as ox
import networkx as nx

graph_path = Path(__file__).resolve().parents[2] / "datasets" / "bengaluru_roads.graphml"

print("VERIFYING BENGALURU ROAD GRAPH")
print("-" * 45)

if not graph_path.exists():
    raise FileNotFoundError(f"Graph file missing: {graph_path}")

G = ox.load_graphml(graph_path)

print("File exists: Yes")
print("File size (MB):", round(graph_path.stat().st_size / (1024 * 1024), 2))
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
print("Directed:", G.is_directed())
print("Graph type:", type(G).__name__)
print("CRS:", G.graph.get("crs"))
print("Has isolated nodes:", len(list(nx.isolates(G))) > 0)

if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
    raise RuntimeError("Graph verification failed.")

print("-" * 45)
print("ROAD GRAPH VERIFICATION SUCCESSFUL!")
