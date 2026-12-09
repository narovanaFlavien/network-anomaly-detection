
import { useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router";

import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

import {
  AlertRealtimeProvider,
  useAlertRealtime,
} from "../../contexts/AlertRealtimeContext";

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

function AlertToast() {
  const { activeToast, dismissToast } = useAlertRealtime();
  const navigate = useNavigate();

  if (!activeToast) return null;

  const alert = activeToast.alert;

  return (
    <div className="fixed right-4 top-20 z-50 w-[calc(100%-2rem)] max-w-sm animate-in slide-in-from-right rounded-xl border border-slate-700 bg-slate-900 p-4 shadow-2xl">
      <div className="flex items-start gap-3">
        <div className="rounded-lg bg-red-500/10 p-2 text-red-400">
          <span className="text-lg">!</span>
        </div>

        <div className="min-w-0 flex-1">
          <p className="font-semibold text-white">
            Nouvelle alerte détectée
          </p>

          <p className="mt-1 text-sm text-slate-300">
            {alert.predicted_class} · Gravité {alert.severity}
          </p>

          <p className="mt-1 truncate text-xs text-slate-500">
            {alert.src_ip ?? "IP inconnue"} → {alert.dst_ip ?? "IP inconnue"}
          </p>

          <button
            onClick={() => {
              dismissToast();
              navigate(`/alerts/${alert.id}`);
            }}
            className="mt-3 text-sm font-medium text-blue-400 hover:text-blue-300"
          >
            Consulter l'alerte
          </button>
        </div>

        <button
          onClick={dismissToast}
          aria-label="Fermer la notification"
          className="text-slate-500 hover:text-white"
        >
          ×
        </button>
      </div>
    </div>
  );
}

function AppLayoutContent() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();

  const title =
    pageTitles[location.pathname] ?? "Network Anomaly Detection";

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

      <AlertToast />
    </div>
  );
}

export default function AppLayout() {
  return (
    <AlertRealtimeProvider>
      <AppLayoutContent />
    </AlertRealtimeProvider>
  );
}
