from pathlib import Path
import time
import json
import networkx as nx
import osmnx as ox
from flask import Flask, jsonify, request
from flask_cors import CORS

from algorithms.routing import prepare_graph, update_astar_heuristic_speed, find_route
from models.predictor import apply_ml_predictions
from traffic.incidents import add_incident, remove_incident, get_incidents

app = Flask(__name__)
CORS(app)

GRAPH_PATH = Path(__file__).resolve().parent.parent / "datasets" / "bengaluru_roads_expanded.graphml"
HOSPITALS_PATH = Path(__file__).resolve().parent / "datasets" / "hospitals.json"
G = None


def get_graph():
    global G
    if G is None:
        if not GRAPH_PATH.exists():
            raise FileNotFoundError(f"Road network not found: {GRAPH_PATH}")
        print("Loading Bengaluru road network...")
        G = ox.load_graphml(GRAPH_PATH)
        prepare_graph(G)
        apply_ml_predictions(G)
        update_astar_heuristic_speed(G)
        for _, _, _, edge in G.edges(keys=True, data=True):
            edge["base_travel_time"] = edge["travel_time"]
        print(f"Road network ready: {len(G.nodes):,} nodes, {len(G.edges):,} edges")
    return G


def read_coordinates(data):
    origin = data.get("origin")
    destination = data.get("destination")
    if not isinstance(origin, dict) or not isinstance(destination, dict):
        raise ValueError("Origin and destination must contain latitude and longitude.")
    start = (float(origin["lat"]), float(origin["lon"]))
    end = (float(destination["lat"]), float(destination["lon"]))
    for lat, lon in (start, end):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid latitude or longitude.")
    return start, end


def route_payload(result):
    return {
        "algorithm": result["algorithm"],
        "number_of_nodes": result["number_of_nodes"],
        "distance_kilometres": result["distance_kilometres"],
        "estimated_travel_time_seconds": result["estimated_travel_time_seconds"],
        "estimated_travel_time_minutes": result["estimated_travel_time_minutes"],
        "road_classes": result["road_classes"],
        "coordinates": result["coordinates"],
    }



@app.route("/api/geocode", methods=["GET"])
def geocode_location():
    query = (request.args.get("q") or "").strip()
    if len(query) < 3:
        return jsonify({"status": "success", "results": []})
    try:
        time.sleep(max(0.0, 1.0 - (time.time() - getattr(geocode_location, "_last_request", 0))))
        geocode_location._last_request = time.time()
        from urllib.parse import urlencode
        from urllib.request import Request, urlopen
        params = urlencode({"q": query, "format": "jsonv2", "limit": 6, "addressdetails": 1, "countrycodes": "in"})
        req = Request("https://nominatim.openstreetmap.org/search?" + params, headers={"User-Agent": "EmergencyVehicleRouteOptimizationAcademicProject/1.0 (student prototype)"})
        with urlopen(req, timeout=10) as response:
            import json
            places = json.loads(response.read().decode("utf-8"))
        results = [{"name": place.get("display_name", "Location"), "lat": float(place["lat"]), "lon": float(place["lon"])} for place in places]
        return jsonify({"status": "success", "results": results})
    except Exception as error:
        return jsonify({"status": "error", "message": "Location search is temporarily unavailable. Try a listed hospital or try again."}), 502
@app.route("/api/hospitals", methods=["GET"])
def hospital_directory():
    try:
        with HOSPITALS_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return jsonify({
            "status": "success",
            "count": len(data.get("hospitals", [])),
            "source": data.get("source", "OpenStreetMap contributors"),
            "license": data.get("license", "ODbL"),
            "hospitals": data.get("hospitals", [])
        })
    except (OSError, json.JSONDecodeError) as error:
        return jsonify({"status": "error", "message": "Hospital directory could not be loaded."}), 500


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Emergency Route Optimization Backend is running!", "project": "AI-Based Emergency Vehicle Route Optimization System", "status": "success"})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "backend": "Flask", "message": "Backend API is working correctly"})


@app.route("/api/route", methods=["POST"])
def calculate_route():
    try:
        data = request.get_json(silent=True) or {}
        origin, destination = read_coordinates(data)
        algorithm = data.get("algorithm", "astar").lower()
        if algorithm not in ("astar", "dijkstra"):
            raise ValueError("Algorithm must be astar or dijkstra.")
        result = find_route(get_graph(), origin, destination, algorithm)
        return jsonify({"status": "success", "route": route_payload(result)})
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except nx.NetworkXNoPath:
        return jsonify({"status": "error", "message": "No route found between these locations."}), 404
    except Exception as error:
        app.logger.exception("Route calculation failed")
        return jsonify({"status": "error", "message": str(error)}), 500


@app.route("/api/best-route", methods=["POST"])
def calculate_best_route():
    try:
        data = request.get_json(silent=True) or {}
        origin, destination = read_coordinates(data)
        graph = get_graph()
        results = {name: find_route(graph, origin, destination, name) for name in ("astar", "dijkstra")}
        selected = min(results, key=lambda name: results[name]["estimated_travel_time_seconds"])
        return jsonify({
            "status": "success",
            "route": route_payload(results[selected]),
            "comparison": {
                name: {
                    "distance_kilometres": item["distance_kilometres"],
                    "estimated_travel_time_minutes": item["estimated_travel_time_minutes"]
                } for name, item in results.items()
            }
        })
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except nx.NetworkXNoPath:
        return jsonify({"status": "error", "message": "No route found between these locations."}), 404
    except Exception as error:
        app.logger.exception("Automatic route calculation failed")
        return jsonify({"status": "error", "message": str(error)}), 500


@app.route("/api/compare", methods=["POST"])
def compare_algorithms():
    try:
        data = request.get_json(silent=True) or {}
        origin, destination = read_coordinates(data)
        graph = get_graph()
        results = {}
        for name in ("dijkstra", "astar"):
            started = time.perf_counter()
            route = find_route(graph, origin, destination, name)
            results[name] = {
                "execution_time_ms": round((time.perf_counter() - started) * 1000, 3),
                "distance_kilometres": route["distance_kilometres"],
                "estimated_travel_time_minutes": route["estimated_travel_time_minutes"]
            }
        best = min(results, key=lambda name: results[name]["estimated_travel_time_minutes"])
        fastest = min(results, key=lambda name: results[name]["execution_time_ms"])
        return jsonify({"status": "success", "comparison": results, "best_route_algorithm": best, "fastest_execution_algorithm": fastest})
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except nx.NetworkXNoPath:
        return jsonify({"status": "error", "message": "No route found between these locations."}), 404
    except Exception as error:
        app.logger.exception("Algorithm comparison failed")
        return jsonify({"status": "error", "message": str(error)}), 500


@app.route("/api/incidents", methods=["GET"])
def list_incidents():
    return jsonify({"status": "success", "incidents": get_incidents()})


@app.route("/api/incidents", methods=["POST"])
def create_incident():
    try:
        data = request.get_json(silent=True) or {}
        lat, lon = float(data["lat"]), float(data["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid latitude or longitude.")
        incident = add_incident(get_graph(), lat, lon, data.get("type", "congestion"), data.get("severity", "medium"))
        return jsonify({"status": "success", "incident": incident}), 201
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        app.logger.exception("Incident creation failed")
        return jsonify({"status": "error", "message": str(error)}), 500


@app.route("/api/incidents/<incident_id>", methods=["DELETE"])
def delete_incident(incident_id):
    try:
        if not remove_incident(get_graph(), incident_id):
            return jsonify({"status": "error", "message": "Incident not found."}), 404
        return jsonify({"status": "success", "message": "Incident removed. Road costs restored."})
    except Exception as error:
        app.logger.exception("Incident removal failed")
        return jsonify({"status": "error", "message": str(error)}), 500


if __name__ == "__main__":
    print("Preparing road network and ML traffic model before API startup...")
    get_graph()
    print("Backend startup preparation complete.")
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)

