
import { Menu, CircleCheck, CircleX, LoaderCircle } from "lucide-react";

import { useBackendHealth } from "../../hooks/useBackendHealth";
import type { WebSocketStatus } from "../../hooks/useAlertWebSocket";

interface TopbarProps {
  title: string;
  onMenuClick: () => void;
  websocketStatus: WebSocketStatus;
}

export default function Topbar({ title, onMenuClick, websocketStatus, }: TopbarProps) {
  const backendStatus = useBackendHealth();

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
        <span className="mx-2 h-4 border-l border-slate-700" />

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
              ? "Connexion temps réel..."
              : "Temps réel déconnecté"}
        </span>
      </div>
    </header>
  );
}
