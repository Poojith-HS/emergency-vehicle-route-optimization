from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point

root = Path(__file__).resolve().parents[2]
path = root / "datasets" / "bengaluru_expanded_boundary.geojson"

boundary = gpd.read_file(path).to_crs("EPSG:4326")
polygon = boundary.geometry.union_all()

locations = {
    "Majestic": Point(77.5713, 12.9767),
    "Electronic City": Point(77.6770, 12.8399),
    "North Bengaluru": Point(77.5946, 13.1000),
    "South Bengaluru": Point(77.5946, 12.9000)
}

print("=" * 60)
print("EXPANDED BOUNDARY VERIFICATION")
print("=" * 60)

print("File exists:", path.exists())
print("Geometry type:", polygon.geom_type)
print("Geometry valid:", polygon.is_valid)
print("CRS:", boundary.crs)
print("Area (sq. km):", round(
    gpd.GeoSeries([polygon], crs="EPSG:4326")
    .to_crs("EPSG:32643").area.iloc[0] / 1_000_000, 2
))

print("\nLocation coverage:")
for name, point in locations.items():
    print(f"{name}: {'INSIDE' if polygon.covers(point) else 'OUTSIDE'}")

if not polygon.is_valid:
    raise RuntimeError("Expanded boundary is invalid.")

if not all(polygon.covers(point) for point in locations.values()):
    raise RuntimeError("One or more test locations are outside the boundary.")

print("\nEXPANDED BOUNDARY VERIFICATION SUCCESSFUL!")
