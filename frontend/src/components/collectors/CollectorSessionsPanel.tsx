
import { useEffect, useState } from "react";
import {
  RefreshCw,
  Clock,
  Activity,
  AlertCircle,
} from "lucide-react";

import { getCollectorSessions } from "../../services/captureSessionService";
import type { CaptureSession } from "../../types/captureSession";

interface Props {
  collectorId: number;
}

function formatDate(date: string | null): string {
  if (!date) return "En cours";

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Date inconnue";
  }

  return parsedDate.toLocaleString("fr-FR");
}

export default function CollectorSessionsPanel({
  collectorId,
}: Props) {
  const [sessions, setSessions] = useState<CaptureSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadSessions(showLoading = false) {
        try {
        if (showLoading && !cancelled) {
            setLoading(true);
        }

        setError(null);

        const data = await getCollectorSessions(collectorId);

        if (!cancelled) {
            setSessions(data);
        }
        } catch {
        if (!cancelled) {
            setError("Impossible de récupérer les sessions.");
        }
        } finally {
        if (!cancelled && showLoading) {
            setLoading(false);
        }
        }
    }

    void loadSessions(true);

    const intervalId = window.setInterval(() => {
        void loadSessions();
    }, 3000);

    return () => {
        cancelled = true;
        window.clearInterval(intervalId);
    };
    }, [collectorId]);

  if (loading) {
    return (
      <div className="flex items-center gap-2 py-5 text-sm text-slate-400">
        <RefreshCw size={16} className="animate-spin" />
        Chargement des sessions...
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center gap-2 py-5 text-sm text-red-400">
        <AlertCircle size={17} />
        {error}
      </div>
    );
  }

  if (sessions.length === 0) {
    return (
      <p className="py-5 text-sm text-slate-500">
        Aucune session de capture enregistrée pour ce collecteur.
      </p>
    );
  }

  return (
    <div className="space-y-3 py-4">
      <h3 className="text-sm font-semibold text-white">
        Historique des sessions ({sessions.length})
      </h3>

      <div className="space-y-3">
        {sessions.map((session) => {
          const isRunning = session.status === "RUNNING";

          return (
            <div
              key={session.id}
              className="rounded-lg border border-slate-700 bg-slate-950/60 p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-blue-500/10 p-2">
                    <Activity size={18} className="text-blue-400" />
                  </div>

                  <div>
                    <p className="text-sm font-medium text-white">
                      Session #{session.id}
                    </p>
                    <p className="text-xs text-slate-500">
                      {session.mode === "MONITORING"
                        ? "Surveillance"
                        : "Apprentissage"}
                    </p>
                  </div>
                </div>

                <span
                  className={`rounded-full px-3 py-1 text-xs font-medium ${
                    isRunning
                      ? "bg-emerald-500/10 text-emerald-400"
                      : "bg-slate-500/10 text-slate-400"
                  }`}
                >
                  {isRunning ? "En cours" : session.status}
                </span>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <div>
                  <p className="text-xs text-slate-500">Interface</p>
                  <p className="mt-1 text-sm text-slate-300">
                    {session.interface_name}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500">Flows reçus</p>
                  <p className="mt-1 text-sm font-medium text-white">
                    {session.flows_received.toLocaleString("fr-FR")}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500">Début</p>
                  <div className="mt-1 flex items-center gap-2 text-sm text-slate-300">
                    <Clock size={14} />
                    {formatDate(session.started_at)}
                  </div>
                </div>

                <div>
                  <p className="text-xs text-slate-500">Fin</p>
                  <p className="mt-1 text-sm text-slate-300">
                    {formatDate(session.ended_at)}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
