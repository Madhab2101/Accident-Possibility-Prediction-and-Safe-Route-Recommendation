import React, { useState } from "react";
import MapView from "./MapView";
import ModalChart from "./ModalChart";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [source, setSource] = useState("");
  const [destination, setDestination] = useState("");
  const [age, setAge] = useState(30);

  const [routes, setRoutes] = useState([]);
  const [explain, setExplain] = useState(null);

  async function findRoutes() {
    if (!source || !destination) {
      alert("Enter both source and destination");
      return;
    }

    const res = await fetch(`${API_BASE}/recommend`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source, destination, driver_age: Number(age) }),
    });

    const data = await res.json();
    setRoutes(data.routes || []);
  }

  async function explainRoute(idx) {
    const res = await fetch(`${API_BASE}/explain_route/${idx}`);
    const data = await res.json();
    setExplain(data);
  }

  return (
    <div className="w-full min-h-screen bg-gray-100 text-gray-900">
      {/* HEADER */}
      <div className="bg-white shadow p-4 text-2xl font-semibold text-center">
        Safer Route Bengaluru
      </div>

      {/* INPUT CARD */}
      <div className="max-w-4xl mx-auto mt-6 bg-white shadow rounded p-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="font-medium">Source</label>
            <input
              className="w-full border rounded px-3 py-2 mt-1"
              placeholder="BTM Layout, Bengaluru"
              value={source}
              onChange={(e) => setSource(e.target.value)}
            />
          </div>

          <div>
            <label className="font-medium">Destination</label>
            <input
              className="w-full border rounded px-3 py-2 mt-1"
              placeholder="Whitefield, Bengaluru"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
            />
          </div>

          <div>
            <label className="font-medium">Driver Age</label>
            <input
              type="number"
              className="w-full border rounded px-3 py-2 mt-1"
              value={age}
              onChange={(e) => setAge(e.target.value)}
            />
          </div>
        </div>

        <button
          onClick={findRoutes}
          className="mt-4 bg-blue-600 text-white px-4 py-2 rounded shadow hover:bg-blue-700"
        >
          Find Safer Routes
        </button>
      </div>

      {/* ROUTES LIST */}
      <div className="max-w-4xl mx-auto mt-6">
        {routes.length > 0 && (
          <div className="bg-white shadow rounded p-6">
            <h2 className="text-xl font-semibold mb-4">Recommended Routes</h2>

            <div className="space-y-4">
              {routes.map((rt, idx) => (
                <div
                  key={idx}
                  className="p-4 border rounded shadow-sm bg-gray-50 flex justify-between"
                >
                  <div>
                    <div className="font-semibold">Route {idx + 1}</div>
                    <div>Risk Score: {rt.risk.toFixed(3)}</div>
                    <div>Distance: {rt.distance_km.toFixed(2)} km</div>
                    <div>Travel Time: {rt.travel_time_min.toFixed(1)} min</div>
                  </div>

                  <button
                    className="bg-blue-600 text-white px-3 py-1 rounded self-center"
                    onClick={() => explainRoute(idx)}
                  >
                    Explain
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* MAP */}
      <div className="max-w-6xl mx-auto mt-6 shadow border rounded overflow-hidden">
        <MapView routes={routes} />
      </div>

      {explain && (
        <ModalChart explain={explain} onClose={() => setExplain(null)} />
      )}
    </div>
  );
}
