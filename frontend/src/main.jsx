import React from "react";
import ReactDOM from "react-dom/client";
// Fonts are bundled from npm (no requests to outside servers).
import "@fontsource-variable/manrope";
import "@fontsource-variable/fraunces";
import App from "./App.jsx";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
