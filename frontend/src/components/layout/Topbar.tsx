
import { useState } from "react";
import { useNavigate } from "react-router";
import {
  Menu,
  CircleCheck,
  CircleX,
  LoaderCircle,
  Bell,
  CheckCheck,
} from "lucide-react";

import { useBackendHealth } from "../../hooks/useBackendHealth";
import { useAlertRealtime } from "../../contexts/AlertRealtimeContext";

interface TopbarProps {
  title: string;
  onMenuClick: () => void;
}

function formatNotificationDate(date: string): string {
  return new Date(date).toLocaleTimeString("fr-FR", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function Topbar({ title, onMenuClick }: TopbarProps) {
  const backendStatus = useBackendHealth();
  const navigate = useNavigate();

  const {
    status: websocketStatus,
    notifications,
    unreadCount,
    markNotificationRead,
    markAllNotificationsRead,
  } = useAlertRealtime();

  const [notificationsOpen, setNotificationsOpen] = useState(false);

  const statusConfig = {
    checking: {
      label: "Vérification...",
      color: "text-amber-400",
      icon: LoaderCircle,
    },
    online: {
      label: "Backend connecté",
      color: "text-emerald-400",
      icon: CircleCheck,
    },
    offline: {
      label: "Backend indisponible",
      color: "text-red-400",
      icon: CircleX,
    },
  };

  const currentStatus = statusConfig[backendStatus];
  const StatusIcon = currentStatus.icon;

  function openAlert(alertId: number) {
    markNotificationRead(alertId);
    setNotificationsOpen(false);
    navigate(`/alerts/${alertId}`);
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-800 bg-slate-950/95 px-4 backdrop-blur sm:px-6">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenuClick}
          aria-label="Ouvrir le menu"
          className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
        >
          <Menu size={21} />
        </button>

        <h2 className="text-lg font-semibold text-white">{title}</h2>
      </div>

      <div className="flex items-center gap-3">
        {/* État du backend */}
        <div className="flex items-center gap-2">
          <StatusIcon
            size={17}
            className={`${currentStatus.color} ${
              backendStatus === "checking" ? "animate-spin" : ""
            }`}
          />

          <span
            aria-live="polite"
            className={`hidden text-xs font-medium sm:inline ${currentStatus.color}`}
          >
            {currentStatus.label}
          </span>
        </div>

        <span className="h-5 border-l border-slate-700" />

        {/* État WebSocket */}
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${
              websocketStatus === "connected"
                ? "bg-emerald-400"
                : websocketStatus === "connecting"
                  ? "animate-pulse bg-amber-400"
                  : "bg-red-400"
            }`}
          />

          <span className="hidden text-xs font-medium text-slate-400 sm:inline">
            {websocketStatus === "connected"
              ? "Temps réel actif"
              : websocketStatus === "connecting"
                ? "Connexion..."
                : "Déconnecté"}
          </span>
        </div>

        <span className="h-5 border-l border-slate-700" />

        {/* Centre de notifications */}
        <div className="relative">
          <button
            onClick={() => setNotificationsOpen((open) => !open)}
            aria-label="Ouvrir les notifications"
            aria-expanded={notificationsOpen}
            className="relative rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
          >
            <Bell size={20} />

            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            )}
          </button>

          {notificationsOpen && (
            <div className="absolute right-0 top-12 z-50 w-80 overflow-hidden rounded-xl border border-slate-700 bg-slate-900 shadow-2xl sm:w-96">
              <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
                <div>
                  <h3 className="font-semibold text-white">
                    Notifications
                  </h3>
                  <p className="text-xs text-slate-500">
                    {unreadCount} non lue(s)
                  </p>
                </div>

                <button
                  onClick={markAllNotificationsRead}
                  disabled={unreadCount === 0}
                  className="flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300 disabled:opacity-40"
                >
                  <CheckCheck size={15} />
                  Tout lire
                </button>
              </div>

              <div className="max-h-96 overflow-y-auto">
                {notifications.length === 0 ? (
                  <div className="px-4 py-10 text-center text-sm text-slate-500">
                    Aucune notification pour le moment.
                  </div>
                ) : (
                  notifications.map((notification) => {
                    const alert = notification.alert;

                    return (
                      <button
                        key={notification.id}
                        onClick={() => openAlert(alert.id)}
                        className={`w-full border-b border-slate-800 px-4 py-3 text-left transition hover:bg-slate-800/70 ${
                          notification.read ? "" : "bg-blue-500/5"
                        }`}
                      >
                        <div className="flex items-start gap-3">
                          <span
                            className={`mt-1 h-2 w-2 shrink-0 rounded-full ${
                              notification.read
                                ? "bg-slate-600"
                                : "bg-blue-400"
                            }`}
                          />

                          <div className="min-w-0 flex-1">
                            <div className="flex items-center justify-between gap-2">
                              <p className="text-sm font-medium text-white">
                                {alert.predicted_class}
                              </p>

                              <span className="shrink-0 text-[10px] text-slate-500">
                                {formatNotificationDate(
                                  notification.receivedAt
                                )}
                              </span>
                            </div>

                            <p className="mt-1 text-xs text-slate-400">
                              Gravité : {alert.severity}
                            </p>

                            <p className="mt-1 truncate text-xs text-slate-500">
                              {alert.src_ip ?? "IP inconnue"} →{" "}
                              {alert.dst_ip ?? "IP inconnue"}
                            </p>
                          </div>
                        </div>
                      </button>
                    );
                  })
                )}
              </div>

              <button
                onClick={() => {
                  setNotificationsOpen(false);
                  navigate("/alerts");
                }}
                className="w-full px-4 py-3 text-center text-sm font-medium text-blue-400 hover:bg-slate-800"
              >
                Voir toutes les alertes
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
