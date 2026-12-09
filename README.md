# AI-Based Emergency Vehicle Route Optimization System with Dynamic Rerouting

## 1. Project Overview

The AI-Based Emergency Vehicle Route Optimization System is a web-based application designed to calculate efficient routes for emergency vehicles such as ambulances and fire engines.

The system uses road network data from OpenStreetMap, graph algorithms, machine learning-based travel-time prediction, and simulated traffic incidents to calculate routes and support dynamic rerouting.

## 2. Objectives

- Calculate efficient emergency vehicle routes.
- Implement A* and Dijkstra shortest-path algorithms.
- Display routes on an interactive map.
- Predict estimated travel time using a Random Forest model.
- Simulate traffic congestion, accidents, and road blockages.
- Update route costs when incidents are added or removed.
- Provide a simple dashboard for route planning.

## 3. Technologies Used

### Frontend
- React.js
- Vite
- JavaScript
- React-Leaflet
- Leaflet
- OpenStreetMap

### Backend
- Python
- Flask
- Flask-CORS
- NetworkX
- OSMnx
- Pyrosm

### Machine Learning
- Scikit-learn
- Random Forest Regression
- Pandas
- NumPy
- Joblib

### Data
- OpenStreetMap road network data
- Synthetic traffic training dataset

## 4. Project Architecture

The application follows a frontend-backend architecture.

1. The user enters the origin and destination.
2. React sends a route request to the Flask API.
3. The backend loads the Bengaluru road network.
4. The routing algorithm calculates a suitable path.
5. The machine learning model provides estimated travel times.
6. The backend returns route information and coordinates.
7. React displays the route on the interactive map.

Traffic incidents can modify road travel-time weights and trigger route recalculation.

## 5. Algorithms

### Dijkstra Algorithm
Dijkstra's algorithm calculates the shortest path using the configured travel-time edge weights.

### A* Algorithm
A* uses a heuristic to guide the search towards the destination while calculating a route.

Both algorithms are available through the dashboard.

## 6. Machine Learning

A Random Forest Regression model is used to estimate road travel times.

The model was trained using 6,000 synthetic traffic records.

Training results:
- Training records: 4,800
- Testing records: 1,200
- Mean Absolute Error: 68.99 seconds
- R² Score: 0.9538

These results are from a synthetic dataset and do not represent validated real-world Bengaluru traffic prediction accuracy.

## 7. Dynamic Traffic Simulation

The system supports three simulated incident types:

- Traffic congestion
- Road accidents
- Road blockages

Users can select incident severity and add or remove incidents through the dashboard.

The backend updates affected road-edge costs and recalculates the route.

## 8. Road Network Dataset

The road network is extracted from OpenStreetMap data using Pyrosm.

The extracted graph contains approximately:
- 222,069 nodes
- 548,864 directed edges

The geographic coverage uses a Bengaluru boundary with an additional 5 km buffer. It is not an official administrative boundary.

## 9. Installation and Execution

### Backend

Open PowerShell and run:

```powershell
Set-Location "D:\5th sem\mini-project\v2\backend"
& ".\.venv\Scripts\python.exe" app.py
```

Backend URL:

http://127.0.0.1:5000/

### Frontend

Open another PowerShell window:

```powershell
Set-Location "D:\5th sem\mini-project\v2\frontend"
npm run dev
```

Frontend URL:

http://localhost:5173/

## 10. Features

- Interactive Bengaluru road map.
- Origin and destination selection.
- A* and Dijkstra routing.
- Estimated travel time and route distance.
- Traffic incident simulation.
- Dynamic route cost updates.
- Machine learning-based travel-time estimation.

## 11. Limitations

- The system does not use live traffic feeds.
- Traffic incidents are simulated.
- Travel-time predictions are based on a synthetic training dataset.
- Road speeds are assumed or derived from available road attributes.
- The extracted road network may not represent every accessible emergency vehicle road.
- The system is a prototype and is not intended for real emergency dispatch.

## 12. Future Enhancements

- Integration with verified live traffic data.
- Training with real historical traffic datasets.
- Ambulance GPS tracking.
- Emergency vehicle priority signals.
- Database persistence for incident records.
- Mobile application support.
- Improved road closure and incident modelling.

## 13. Conclusion

The project demonstrates how graph algorithms, machine learning, geographic road network data, and simulated traffic incidents can be combined to build an emergency vehicle route optimization prototype.

It provides a foundation for further development of intelligent emergency transportation systems.
