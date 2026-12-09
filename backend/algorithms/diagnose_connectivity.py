from pathlib import Path
import sys
import osmnx as ox
import networkx as nx

backend_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_path))

project_root = backend_path.parent
graph_path = project_root / "datasets" / "bengaluru_roads.graphml"

print("=" * 60)
print("BENGALURU ROAD CONNECTIVITY DIAGNOSTIC")
print("=" * 60)

print("\n1. Loading road graph...")
G = ox.load_graphml(graph_path)

origin = (12.9767, 77.5713)
destination = (12.8399, 77.6770)

print("\n2. Finding nearest road nodes...")
source = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
target = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])

print("Majestic nearest node:", source)
print("Electronic City nearest node:", target)
print("Source coordinates:", G.nodes[source]["y"], G.nodes[source]["x"])
print("Target coordinates:", G.nodes[target]["y"], G.nodes[target]["x"])

print("\n3. Checking directed connectivity...")
print("Majestic -> Electronic City:", nx.has_path(G, source, target))
print("Electronic City -> Majestic:", nx.has_path(G, target, source))

print("\n4. Checking weakly connected components...")
components = list(nx.weakly_connected_components(G))
components.sort(key=len, reverse=True)

print("Total weakly connected components:", len(components))
print("Largest component sizes:", [len(c) for c in components[:10]])

source_component = next(i for i, c in enumerate(components) if source in c)
target_component = next(i for i, c in enumerate(components) if target in c)

print("Majestic component number:", source_component + 1)
print("Majestic component size:", len(components[source_component]))
print("Electronic City component number:", target_component + 1)
print("Electronic City component size:", len(components[target_component]))
print("Both nodes in same weak component:", source_component == target_component)

print("\n5. Checking reverse-direction route...")
if nx.has_path(G, target, source):
    print("A route exists from Electronic City to Majestic.")
else:
    print("No route exists in the reverse direction either.")

print("\n" + "=" * 60)
print("CONNECTIVITY DIAGNOSTIC COMPLETED")
print("=" * 60)
