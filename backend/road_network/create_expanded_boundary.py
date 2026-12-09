from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point

root = Path(__file__).resolve().parents[2]

input_path = root / "datasets" / "bengaluru_boundary.geojson"
output_path = root / "datasets" / "bengaluru_expanded_boundary.geojson"

destination = Point(77.6770, 12.8399)
buffer_metres = 5000

print("=" * 65)
print("CREATING EXPANDED BENGALURU EXTRACTION BOUNDARY")
print("=" * 65)

print("\n1. Loading original boundary...")
boundary = gpd.read_file(input_path).to_crs("EPSG:4326")
original = boundary.geometry.union_all()

print("Original boundary loaded.")

print("\n2. Creating 5 km outward buffer...")
projected = gpd.GeoSeries([original], crs="EPSG:4326").to_crs("EPSG:32643")
expanded_geometry = projected.iloc[0].buffer(buffer_metres)

expanded = gpd.GeoDataFrame(
    {"name": ["Bengaluru Expanded Project Coverage"]},
    geometry=[expanded_geometry],
    crs="EPSG:32643"
).to_crs("EPSG:4326")

print("\n3. Verifying Electronic City destination...")
expanded_polygon = expanded.geometry.iloc[0]

if not expanded_polygon.covers(destination):
    raise RuntimeError(
        "The 5 km expanded boundary still does not include the destination. "
        "No output file was saved."
    )

print("Destination included: YES")

print("\n4. Saving expanded boundary...")
expanded.to_file(output_path, driver="GeoJSON")

print("\n5. Boundary details...")
print("Original area (sq. km):",
      round(gpd.GeoSeries([original], crs="EPSG:4326").to_crs("EPSG:32643").area.iloc[0] / 1_000_000, 2))
print("Expanded area (sq. km):",
      round(expanded_geometry.area / 1_000_000, 2))
print("Expanded bounds:", expanded.total_bounds)
print("Output file:", output_path)
print("File exists:", output_path.exists())

print("\n" + "=" * 65)
print("EXPANDED BOUNDARY CREATED SUCCESSFULLY!")
print("=" * 65)
