from pathlib import Path
import sys
import osmnx as ox
import networkx as nx

backend_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_path))

graph_path = backend_path.parent / "datasets" / "bengaluru_roads.graphml"

print("=" * 65)
print("DIRECTED ROAD CONNECTIVITY INSPECTION")
print("=" * 65)

G = ox.load_graphml(graph_path)

origin = (12.9767, 77.5713)
destination = (12.8399, 77.6770)

source = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
target = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])

print("\n1. Checking node degrees...")
print("Majestic outgoing edges:", G.out_degree(source))
print("Majestic incoming edges:", G.in_degree(source))
print("Electronic City outgoing edges:", G.out_degree(target))
print("Electronic City incoming edges:", G.in_degree(target))

print("\n2. Checking strongly connected components...")
components = list(nx.strongly_connected_components(G))
components.sort(key=len, reverse=True)

print("Total strongly connected components:", len(components))
print("Largest component sizes:", [len(c) for c in components[:10]])

source_scc = next(c for c in components if source in c)
target_scc = next(c for c in components if target in c)

print("Majestic SCC size:", len(source_scc))
print("Electronic City SCC size:", len(target_scc))
print("Both locations in same strongly connected component:",
      source_scc is target_scc)

print("\n3. Checking reachability...")
reachable_from_source = nx.descendants(G, source)
can_reach_target = nx.ancestors(G, target)

print("Nodes reachable from Majestic:", len(reachable_from_source) + 1)
print("Nodes that can reach Electronic City:", len(can_reach_target) + 1)
print("Can Majestic reach Electronic City:", target in reachable_from_source)

print("\n4. Inspecting road edges around Majestic...")
for u, v, key, data in list(G.out_edges(source, keys=True, data=True))[:10]:
    print({
        "to": v,
        "highway": data.get("highway"),
        "oneway": data.get("oneway"),
        "name": data.get("name")
    })

print("\n5. Inspecting road edges around Electronic City...")
for u, v, key, data in list(G.out_edges(target, keys=True, data=True))[:10]:
    print({
        "to": v,
        "highway": data.get("highway"),
        "oneway": data.get("oneway"),
        "name": data.get("name")
    })

print("\n" + "=" * 65)
print("DIRECTED CONNECTIVITY INSPECTION COMPLETED")
print("=" * 65)
