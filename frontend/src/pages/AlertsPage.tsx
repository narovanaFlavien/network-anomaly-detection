
import { useCallback, useEffect, useState, } from "react";
// import { Link } from "react-router-dom";
import { Link } from "react-router"
import {
  RefreshCw,
  AlertTriangle,
  Search,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";

import { getAlerts } from "../services/alertService";
import type {
  Alert,
  PredictedClass,
} from "../types/alert";
import { useAlertRealtime } from "../contexts/AlertRealtimeContext";

const PAGE_SIZE = 20;

const classConfig: Record<
  PredictedClass,
  { label: string; className: string }
> = {
  NORMAL: {
    label: "Normal",
    className: "bg-emerald-500/10 text-emerald-400",
  },
  SSH: {
    label: "SSH",
    className: "bg-blue-500/10 text-blue-400",
  },
  PORT_SCAN: {
    label: "Port Scan",
    className: "bg-red-500/10 text-red-400",
  },
  UNKNOWN: {
    label: "Inconnu",
    className: "bg-amber-500/10 text-amber-400",
  },
};

function formatDate(date: string): string {
  const parsed = new Date(date);

  return Number.isNaN(parsed.getTime())
    ? "Date inconnue"
    : parsed.toLocaleString("fr-FR");
}

function formatConfidence(value: number | null): string {
  return value === null ? "N/A" : `${(value * 100).toFixed(1)} %`;
}

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [total, setTotal] = useState(0);

  const [predictedClass, setPredictedClass] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("");

  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const { lastAlert, connectionVersion } = useAlertRealtime();

  const loadAlerts = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const data = await getAlerts({
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
        predicted_class: predictedClass || undefined,
        severity: severity || undefined,
        status: status || undefined,
        });

        setAlerts(data.items);
        setTotal(data.total);
    } catch {
      setError("Impossible de récupérer les alertes.");
    } finally {
      setLoading(false);
    }
  }, [page, predictedClass, severity, status]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts, lastAlert, connectionVersion]);

  const filteredAlerts = alerts.filter((alert) => {
    const query = search.toLowerCase();

    return (
      !query ||
      alert.src_ip?.toLowerCase().includes(query) ||
      alert.dst_ip?.toLowerCase().includes(query) ||
      alert.predicted_class.toLowerCase().includes(query)
    );
  });

//   const canGoNext = alerts.length === PAGE_SIZE;
    const canGoNext = (page + 1) * PAGE_SIZE < total;

  function changeFilter(
    setter: (value: string) => void,
    value: string
  ) {
    setter(value);
    setPage(0);
  }

  return (
    <section className="space-y-6">
      {/* En-tête */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Alertes réseau
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Consultez les communications signalées par le système de détection.
          </p>
        </div>

        <button
          onClick={() => void loadAlerts()}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Actualiser
        </button>
      </div>

      {/* Indicateurs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <p className="text-sm text-slate-400">
            Alertes sur cette page
          </p>
          <p className="mt-2 text-3xl font-bold text-white">
            {alerts.length}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <p className="text-sm text-slate-400">
            Résultats après recherche
          </p>
          <p className="mt-2 text-3xl font-bold text-white">
            {filteredAlerts.length}
          </p>
        </div>
      </div>

      {/* Filtres */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
          <div>
            <label className="mb-2 block text-xs font-medium text-slate-400">
              Classe
            </label>
            <select
              value={predictedClass}
              onChange={(e) =>
                changeFilter(setPredictedClass, e.target.value)
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
            >
              <option value="">Toutes les classes</option>
              <option value="SSH">SSH</option>
              <option value="PORT_SCAN">PORT_SCAN</option>
              <option value="UNKNOWN">UNKNOWN</option>
              <option value="NORMAL">NORMAL</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-slate-400">
              Gravité
            </label>
            <select
              value={severity}
              onChange={(e) =>
                changeFilter(setSeverity, e.target.value)
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
            >
              <option value="">Toutes les gravités</option>
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-slate-400">
              Statut
            </label>
            <select
              value={status}
              onChange={(e) =>
                changeFilter(setStatus, e.target.value)
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
            >
              <option value="">Tous les statuts</option>
              <option value="NEW">NEW</option>
              <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
              <option value="RESOLVED">RESOLVED</option>
              <option value="IGNORED">IGNORED</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-slate-400">
              Recherche
            </label>
            <div className="relative">
              <Search
                size={16}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500"
              />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="IP ou classe..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 py-2.5 pl-9 pr-3 text-sm text-white outline-none focus:border-blue-500"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Tableau */}
      <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900">
        <div className="border-b border-slate-800 px-5 py-4">
          <h2 className="font-semibold text-white">
            Historique des alertes
          </h2>
        </div>

        {loading ? (
          <div className="flex justify-center gap-2 py-16 text-sm text-slate-400">
            <RefreshCw size={18} className="animate-spin" />
            Chargement...
          </div>
        ) : error ? (
          <div className="flex flex-col items-center gap-3 py-16 text-red-400">
            <AlertTriangle size={30} />
            <p>{error}</p>
            <button
              onClick={() => void loadAlerts()}
              className="rounded-lg bg-slate-800 px-4 py-2 text-sm text-white"
            >
              Réessayer
            </button>
          </div>
        ) : filteredAlerts.length === 0 ? (
          <div className="py-16 text-center text-sm text-slate-500">
            Aucune alerte ne correspond aux critères.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-950/60 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-4">Date</th>
                  <th className="px-5 py-4">Classe</th>
                  <th className="px-5 py-4">Source</th>
                  <th className="px-5 py-4">Destination</th>
                  <th className="px-5 py-4">Gravité</th>
                  <th className="px-5 py-4">Confiance</th>
                  <th className="px-5 py-4">Statut</th>
                  <th className="px-5 py-4">Détail</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-800">
                {filteredAlerts.map((alert) => {
                  const config =
                    classConfig[alert.predicted_class] ??
                    classConfig.UNKNOWN;

                  return (
                    <tr
                      key={alert.id}
                      className="transition hover:bg-slate-800/40"
                    >
                      <td className="whitespace-nowrap px-5 py-4 text-xs text-slate-400">
                        {formatDate(alert.detected_at)}
                      </td>

                      <td className="px-5 py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-medium ${config.className}`}
                        >
                          {config.label}
                        </span>
                      </td>

                      <td className="px-5 py-4 text-slate-300">
                        {alert.src_ip || "—"}
                        <span className="block text-xs text-slate-500">
                          {alert.src_port ?? "—"}
                        </span>
                      </td>

                      <td className="px-5 py-4 text-slate-300">
                        {alert.dst_ip || "—"}
                        <span className="block text-xs text-slate-500">
                          {alert.dst_port ?? "—"}
                        </span>
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-300">
                        {alert.severity}
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-300">
                        {formatConfidence(alert.confidence)}
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-300">
                        {alert.status}
                      </td>

                      <td className="px-5 py-4">
                        <Link
                          to={`/alerts/${alert.id}`}
                          className="text-blue-400 hover:text-blue-300"
                        >
                          Consulter
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {!loading && !error && (
          <div className="flex items-center justify-between border-t border-slate-800 px-5 py-4">
            <p className="text-xs text-slate-500">
              Page {page + 1} · {alerts.length} résultat(s) chargé(s)
            </p>

            <div className="flex gap-2">
              <button
                onClick={() => setPage((current) => Math.max(0, current - 1))}
                disabled={page === 0}
                className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800 disabled:opacity-30"
                aria-label="Page précédente"
              >
                <ChevronLeft size={17} />
              </button>

              <button
                onClick={() => setPage((current) => current + 1)}
                disabled={!canGoNext}
                className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800 disabled:opacity-30"
                aria-label="Page suivante"
              >
                <ChevronRight size={17} />
              </button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
