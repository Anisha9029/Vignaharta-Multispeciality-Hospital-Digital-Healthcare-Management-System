import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { useApplyTheme } from "./lib/store";
import { ToastProvider } from "./components/ui";
import "./styles/global.css";

function ThemedApp() {
  useApplyTheme();
  return <App />;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <ThemedApp />
      </ToastProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
