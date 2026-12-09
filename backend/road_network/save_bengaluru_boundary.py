import osmnx as ox
import geopandas as gpd
from pathlib import Path

print("Retrieving Bengaluru city boundary...")

boundary = ox.geocode_to_gdf("Bengaluru, Karnataka, India")

if boundary.empty:
    raise RuntimeError("No Bengaluru boundary was returned.")

boundary = boundary.to_crs("EPSG:4326")

area = boundary.to_crs("EPSG:32643").geometry.area.sum() / 1_000_000

output = Path("../datasets/bengaluru_boundary.geojson")
output.parent.mkdir(parents=True, exist_ok=True)

boundary.to_file(output, driver="GeoJSON")

print("\nBOUNDARY SAVED SUCCESSFULLY")
print("Name:", boundary.iloc[0].get("name", "Bengaluru"))
print("Area:", round(area, 2), "sq. km")
print("Geometry:", boundary.geometry.iloc[0].geom_type)
print("File:", output.resolve())
print("\nNext: inspect the saved boundary before downloading roads.")
