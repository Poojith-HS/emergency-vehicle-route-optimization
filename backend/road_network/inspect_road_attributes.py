from pathlib import Path
import osmnx as ox

graph_path = Path(__file__).resolve().parents[2] / "datasets" / "bengaluru_roads.graphml"

print("=" * 60)
print("BENGALURU ROAD ATTRIBUTE INSPECTION")
print("=" * 60)

G = ox.load_graphml(graph_path)

print("\nGraph summary:")
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())

u, v, key, data = next(iter(G.edges(keys=True, data=True)))

print("\nSample road segment:")
print("From node:", u)
print("To node:", v)
print("Edge key:", key)

print("\nAvailable attributes:")
for attribute, value in data.items():
    print(f"{attribute}: {value}")

print("\nChecking important attributes across the graph:")

important = ["length", "maxspeed", "highway", "oneway", "access", "motor_vehicle"]

for attribute in important:
    count = sum(
        1 for _, _, _, edge_data in G.edges(keys=True, data=True)
        if attribute in edge_data
    )
    print(f"{attribute}: present on {count} edges")

print("\n" + "=" * 60)
print("ATTRIBUTE INSPECTION COMPLETED!")
print("=" * 60)
