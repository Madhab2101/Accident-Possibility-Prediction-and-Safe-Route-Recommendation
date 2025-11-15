// frontend/src/MapView.jsx
import React, { useState } from "react";
import { MapContainer, TileLayer, Polyline } from "react-leaflet";
import axios from "axios";
import ModalChart from "./ModalChart";

const API_BASE = "http://127.0.0.1:8000";

function colorFromRisk(risk) {
  const r = Math.round(Math.min(255, 510 * risk));
  const g = Math.round(Math.min(255, 510 * (1 - risk)));
  return `rgb(${r},${g},0)`;
}

export default function MapView({ routes }) {
  return (
    <div className="w-full h-full">
      <MapContainer center={[12.97, 77.59]} zoom={12} style={{ height: "70vh", width: "100%" }}>
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {routes.map((r, idx) => {
          if (!r.polyline) return null;
          return (
            <Polyline
              key={idx}
              positions={r.polyline.map((p) => [p[1], p[0]])}
              pathOptions={{
                color: colorFromRisk(r.risk),
                weight: 6,
                opacity: 0.75,
              }}
            />
          );
        })}
      </MapContainer>
    </div>
  );
}
