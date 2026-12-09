import osmnx as ox

queries = [
    "Bengaluru, Karnataka, India",
    "Bruhat Bengaluru Mahanagara Palike, Karnataka, India"
]

for query in queries:
    print("\n" + "=" * 65)
    print("SEARCH:", query)
    print("=" * 65)

    try:
        boundary = ox.geocode_to_gdf(query)

        for index, row in boundary.iterrows():
            print("\nResult:", index + 1)
            print("Name:", row.get("name", "Not available"))
            print("Full name:", row.get("display_name", "Not available"))
            print("Geometry:", row.geometry.geom_type)
            print("Bounds (west, south, east, north):")
            print(row.geometry.bounds)

            projected = boundary.loc[[index]].to_crs("EPSG:32643")
            area_km2 = projected.geometry.area.iloc[0] / 1_000_000
            print("Approximate area:", round(area_km2, 2), "sq. km")

    except Exception as error:
        print("Could not retrieve this boundary:", error)

print("\nBoundary inspection finished.")
