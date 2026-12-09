import os
import time
from pathlib import Path

import osmnx as ox
import geopandas as gpd
import networkx as nx
from shapely.geometry import box

print("=" * 65)
print("BENGALURU CITY-WIDE ROAD DOWNLOAD - CHECKPOINT MODE")
print("=" * 65)

# Load the verified city boundary
boundary = gpd.read_file("../datasets/bengaluru_boundary.geojson")
boundary = boundary.to_crs("EPSG:4326")

if boundary.empty or not boundary.geometry.is_valid.all():
    raise RuntimeError("Invalid Bengaluru boundary.")

polygon = boundary.geometry.union_all()
west, south, east, north = polygon.bounds

# Configure OSMnx
ox.settings.use_cache = True
ox.settings.log_console = True
ox.settings.requests_timeout = 300
ox.settings.overpass_rate_limit = True

# Emergency-vehicle-oriented road selection.
# Local residential roads remain available as fallback connections.
custom_filter = (
    '["highway"~'
    '"motorway|motorway_link|trunk|trunk_link|'
    'primary|primary_link|secondary|secondary_link|'
    'tertiary|tertiary_link|residential|unclassified|living_street"]'
)

# Checkpoint folder
checkpoint_dir = Path("../datasets/bengaluru_road_tiles")
checkpoint_dir.mkdir(parents=True, exist_ok=True)

tile_size = 0.08
row = 0
col = 0
completed = 0
skipped = 0

print("\nCity boundary loaded.")
print("Downloading smaller sections of Bengaluru...")
print("Completed sections will be saved automatically.\n")

y = south

while y < north:
    x = west
    col = 0

    while x < east:
        tile_file = checkpoint_dir / f"tile_r{row:02d}_c{col:02d}.graphml"

        tile_polygon = polygon.intersection(
            box(x, y, min(x + tile_size, east),
                min(y + tile_size, north))
        )

        if tile_polygon.is_empty or tile_polygon.area < 0.000001:
            skipped += 1
            x += tile_size
            col += 1
            continue

        if tile_file.exists():
            print(f"[SAVED] Section row {row}, column {col}")
            x += tile_size
            col += 1
            continue

        print(f"\nDownloading section row {row}, column {col}...")

        success = False

        for attempt in range(1, 4):
            try:
                G_tile = ox.graph_from_polygon(
                    tile_polygon,
                    custom_filter=custom_filter,
                    simplify=True,
                    retain_all=True,
                    truncate_by_edge=True
                )

                if G_tile.number_of_nodes() == 0:
                    raise RuntimeError("No road nodes returned for this section.")

                ox.save_graphml(G_tile, filepath=tile_file)

                print(
                    f"[SAVED] {G_tile.number_of_nodes()} nodes, "
                    f"{G_tile.number_of_edges()} edges"
                )

                completed += 1
                success = True
                break

            except Exception as error:
                print(f"Attempt {attempt} failed: {error}")

                if attempt < 3:
                    wait = attempt * 30
                    print(f"Waiting {wait} seconds before retry...")
                    time.sleep(wait)

        if not success:
            raise RuntimeError(
                f"Section row {row}, column {col} failed. "
                "Earlier saved sections are preserved. "
                "Run this script again later to resume."
            )

        time.sleep(5)
        x += tile_size
        col += 1

    y += tile_size
    row += 1

# Load and combine all completed sections
print("\n" + "=" * 65)
print("COMBINING DOWNLOADED ROAD SECTIONS")
print("=" * 65)

tile_files = sorted(checkpoint_dir.glob("*.graphml"))

if not tile_files:
    raise RuntimeError("No downloaded road sections found.")

graphs = [ox.load_graphml(filepath=file) for file in tile_files]

G = nx.compose_all(graphs)

if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
    raise RuntimeError("Combined road network is empty.")

# Save the complete city-wide graph
final_file = Path("../datasets/bengaluru_roads.graphml")
ox.save_graphml(G, filepath=final_file)

print("\n" + "=" * 65)
print("BENGALURU ROAD NETWORK SAVED SUCCESSFULLY")
print("=" * 65)
print("Downloaded sections:", len(tile_files))
print("Newly downloaded sections:", completed)
print("Empty boundary sections skipped:", skipped)
print("Total nodes:", G.number_of_nodes())
print("Total edges:", G.number_of_edges())
print("Final file:", final_file.resolve())
print("File size:", round(final_file.stat().st_size / (1024 * 1024), 2), "MB")
print("\nCITY-WIDE ROAD NETWORK READY!")
