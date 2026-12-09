import math
import re
import networkx as nx
import osmnx as ox

DEFAULT_SPEEDS_KPH = {
    "motorway": 80, "motorway_link": 50, "trunk": 70,
    "trunk_link": 50, "primary": 50, "primary_link": 40,
    "secondary": 40, "secondary_link": 35, "tertiary": 35,
    "tertiary_link": 30, "residential": 25, "unclassified": 25,
    "living_street": 10, "road": 25,
}
DEFAULT_SPEED_KPH = 25


def parse_maxspeed(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        speed = float(value)
        return speed if speed > 0 else None
    if isinstance(value, (list, tuple)):
        if not value:
            return None
        value = value[0]
    text = str(value).strip().lower().split(";")[0].strip()
    match = re.search(r"\d+(?:\.\d+)?", text)
    if not match:
        return None
    speed = float(match.group())
    if "mph" in text:
        speed *= 1.609344
    return speed if speed > 0 else None


def get_default_speed(highway):
    if isinstance(highway, (list, tuple)):
        highway = highway[0] if highway else None
    return DEFAULT_SPEEDS_KPH.get(str(highway), DEFAULT_SPEED_KPH)


def prepare_graph(G):
    maximum_speed_mps = 0
    for u, v, key, data in G.edges(keys=True, data=True):
        length = float(data.get("length", 0))
        if length <= 0:
            raise ValueError(f"Invalid road length on edge {u} -> {v}")
        recorded_speed = parse_maxspeed(data.get("maxspeed"))
        speed_kph = recorded_speed if recorded_speed is not None else get_default_speed(data.get("highway"))
        speed_mps = speed_kph / 3.6
        data["speed_kph"] = speed_kph
        data["speed_source"] = "OSM recorded speed limit" if recorded_speed is not None else "Estimated from road classification"
        data["travel_time"] = length / speed_mps
        maximum_speed_mps = max(maximum_speed_mps, speed_mps)
    if maximum_speed_mps <= 0:
        raise ValueError("Could not determine a valid maximum speed.")
    G.graph["maximum_speed_mps"] = maximum_speed_mps
    return G


def update_astar_heuristic_speed(G):
    # Conservative lower-bound heuristic after ML and incident weighting.
    maximum_effective_speed = 0
    for _, _, _, data in G.edges(keys=True, data=True):
        length = float(data.get("length", 0))
        travel_time = float(data.get("travel_time", 0))
        if length > 0 and travel_time > 0:
            maximum_effective_speed = max(maximum_effective_speed, length / travel_time)
    if maximum_effective_speed <= 0:
        raise ValueError("Could not calculate a valid A* heuristic speed.")
    G.graph["maximum_speed_mps"] = maximum_effective_speed
    return G


def haversine_distance(lat1, lon1, lat2, lon2):
    radius = 6371000
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def astar_heuristic(G, node1, node2):
    a, b = G.nodes[node1], G.nodes[node2]
    distance = haversine_distance(a["y"], a["x"], b["y"], b["x"])
    return distance / G.graph["maximum_speed_mps"]


def get_shortest_path(G, source, target, algorithm="astar"):
    algorithm = algorithm.lower()
    if algorithm == "dijkstra":
        return nx.dijkstra_path(G, source, target, weight="travel_time")
    if algorithm == "astar":
        return nx.astar_path(
            G, source, target,
            heuristic=lambda u, v: astar_heuristic(G, u, v),
            weight="travel_time"
        )
    raise ValueError("Unsupported algorithm. Choose 'astar' or 'dijkstra'.")


def get_route_details(G, path, algorithm):
    total_distance = 0
    total_travel_time = 0
    road_classes = set()
    for u, v in zip(path[:-1], path[1:]):
        parallel_edges = G.get_edge_data(u, v)
        if not parallel_edges:
            raise RuntimeError(f"Missing road edge: {u} -> {v}")
        edge = min(parallel_edges.values(), key=lambda item: float(item["travel_time"]))
        total_distance += float(edge["length"])
        total_travel_time += float(edge["travel_time"])
        highway = edge.get("highway")
        if isinstance(highway, (list, tuple)):
            highway = highway[0] if highway else "unknown"
        road_classes.add(str(highway or "unknown"))
    coordinates = [[G.nodes[node]["y"], G.nodes[node]["x"]] for node in path]
    return {
        "algorithm": algorithm,
        "path": path,
        "number_of_nodes": len(path),
        "distance_metres": round(total_distance, 2),
        "distance_kilometres": round(total_distance / 1000, 2),
        "estimated_travel_time_seconds": round(total_travel_time, 2),
        "estimated_travel_time_minutes": round(total_travel_time / 60, 2),
        "road_classes": sorted(road_classes),
        "coordinates": coordinates,
    }


def find_route(G, origin, destination, algorithm="astar"):
    source = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
    target = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])
    path = get_shortest_path(G, source, target, algorithm)
    return get_route_details(G, path, algorithm)
