import React from "react";

export default function ModalChart({ explain, onClose }) {
  // SAFETY CHECK → prevents blank screen
  if (!explain || !explain.route || !explain.shap_values) {
    return (
      <div className="absolute top-0 left-0 w-full h-full bg-black/50 flex items-center justify-center">
        <div className="bg-white p-6 rounded shadow text-black">
          <p>No explanation available yet.</p>
          <button
            className="mt-3 px-4 py-2 bg-blue-500 text-white rounded"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    );
  }

  const { route, shap_values } = explain;

  return (
    <div className="absolute top-0 left-0 w-full h-full bg-black/50 flex items-center justify-center">
      <div className="bg-white p-6 rounded shadow-lg w-96">
        <h2 className="text-xl font-bold mb-4 text-black">Risk Explanation</h2>

        <p className="text-black"><b>Route:</b> {route}</p>

        <h3 className="text-lg font-semibold text-black mt-4">Feature Impact:</h3>

        <ul className="list-disc pl-6 text-black">
          {Object.entries(shap_values).map(([feature, value]) => (
            <li key={feature}>
              {feature}: <b>{value.toFixed(3)}</b>
            </li>
          ))}
        </ul>

        <div className="text-right mt-4">
          <button
            className="px-4 py-2 bg-blue-600 text-white rounded"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
