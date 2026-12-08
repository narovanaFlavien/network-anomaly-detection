
import { useState } from "react";
import { Outlet, useLocation } from "react-router";

import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

const pageTitles: Record<string, string> = {
  "/": "Vue générale",
  "/monitoring": "Surveillance réseau",
  "/alerts": "Alertes",
  "/collectors": "Collecteurs",
  "/models": "Modèles IA",
  "/training": "Apprentissage",
  "/statistics": "Statistiques",
  "/settings": "Paramètres",
};

export default function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();

  const title = pageTitles[location.pathname] ?? "Network Anomaly Detection";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="min-h-screen lg:pl-64">
        <Topbar
          title={title}
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main className="p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
