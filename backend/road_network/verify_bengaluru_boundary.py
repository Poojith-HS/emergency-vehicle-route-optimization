import geopandas as gpd
from pathlib import Path

file_path = Path("../datasets/bengaluru_boundary.geojson")

boundary = gpd.read_file(file_path)

print("BOUNDARY FILE INSPECTION")
print("------------------------")
print("File exists:", file_path.exists())
print("Number of features:", len(boundary))
print("CRS:", boundary.crs)
print("Geometry type:", boundary.geometry.iloc[0].geom_type)
print("Geometry valid:", boundary.geometry.is_valid.all())
print("Bounds:", boundary.total_bounds)
print("Area (sq. km):", round(
    boundary.to_crs("EPSG:32643").geometry.area.sum() / 1_000_000, 2
))

if boundary.empty or not boundary.geometry.is_valid.all():
    raise RuntimeError("Boundary inspection failed.")

print("\nBOUNDARY INSPECTION SUCCESSFUL!")
