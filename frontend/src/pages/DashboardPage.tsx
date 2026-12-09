
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router";
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  CircleCheck,
  CircleX,
//   Clock,
  RadioTower,
  RefreshCw,
  Server,
  Wifi,
} from "lucide-react";

import { useBackendHealth } from "../hooks/useBackendHealth";
import { getCollectors } from "../services/collectorService";
import { getCollectorSessions } from "../services/captureSessionService";
import { getModels } from "../services/modelService";
import { getAlerts } from "../services/alertService";

import type { Collector } from "../types/collector";
import type { CaptureSession } from "../types/captureSession";
import type { MLModel } from "../types/model";
import type { Alert } from "../types/alert";
import { useAlertRealtime } from "../contexts/AlertRealtimeContext";

interface RecentSession extends CaptureSession {
  collectorName: string;
}

function formatDate(value: string | null): string {
  if (!value) return "Non disponible";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date inconnue";
  }

  return date.toLocaleString("fr-FR");
}

function getCollectorStatusStyle(status: string): string {
  const styles: Record<string, string> = {
    IDLE: "bg-blue-500/10 text-blue-400",
    STOPPED: "bg-slate-500/10 text-slate-400",
    MONITORING: "bg-emerald-500/10 text-emerald-400",
    TRAINING: "bg-purple-500/10 text-purple-400",
    ERROR: "bg-red-500/10 text-red-400",
  };

  return styles[status] ?? "bg-slate-500/10 text-slate-400";
}

function getSeverityStyle(severity: string): string {
  const styles: Record<string, string> = {
    LOW: "bg-blue-500/10 text-blue-400",
    MEDIUM: "bg-amber-500/10 text-amber-400",
    HIGH: "bg-orange-500/10 text-orange-400",
    CRITICAL: "bg-red-500/10 text-red-400",
  };

  return styles[severity] ?? "bg-slate-500/10 text-slate-400";
}

function getClassStyle(predictedClass: string): string {
  const styles: Record<string, string> = {
    SSH: "bg-amber-500/10 text-amber-400",
    PORT_SCAN: "bg-red-500/10 text-red-400",
    UNKNOWN: "bg-slate-500/10 text-slate-400",
    NORMAL: "bg-emerald-500/10 text-emerald-400",
  };

  return styles[predictedClass] ?? "bg-slate-500/10 text-slate-400";
}

export default function DashboardPage() {
  const backendStatus = useBackendHealth();

  const [collectors, setCollectors] = useState<Collector[]>([]);
  const [models, setModels] = useState<MLModel[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [sessions, setSessions] = useState<RecentSession[]>([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const { lastAlert, connectionVersion } = useAlertRealtime();

  const loadDashboard = useCallback(async (showLoader = false) => {
    if (showLoader) {
      setLoading(true);
    } else {
      setRefreshing(true);
    }

    const newErrors: string[] = [];

    try {
      const [collectorResult, modelResult, alertResult] =
        await Promise.allSettled([
          getCollectors(),
          getModels(),
          getAlerts({ skip: 0, limit: 5 }),
        ]);

      let currentCollectors: Collector[] = [];

      if (collectorResult.status === "fulfilled") {
        currentCollectors = collectorResult.value;
        setCollectors(currentCollectors);
      } else {
        newErrors.push("Impossible de charger les collecteurs.");
      }

      if (modelResult.status === "fulfilled") {
        setModels(modelResult.value);
      } else {
        newErrors.push("Impossible de charger les modèles.");
      }

      if (alertResult.status === "fulfilled") {
        setAlerts(alertResult.value.items);
      } else {
        newErrors.push("Impossible de charger les alertes.");
      }

      // Récupération des sessions de chaque collecteur.
      const sessionResults = await Promise.allSettled(
        currentCollectors.map(async (collector) => {
          const collectorSessions = await getCollectorSessions(
            collector.id
          );

          return collectorSessions.map((session) => ({
            ...session,
            collectorName: collector.name,
          }));
        })
      );

      const allSessions: RecentSession[] = [];

      sessionResults.forEach((result) => {
        if (result.status === "fulfilled") {
          allSessions.push(...result.value);
        } else {
          newErrors.push(
            "Certaines sessions n'ont pas pu être chargées."
          );
        }
      });

      allSessions.sort(
        (a, b) =>
          new Date(b.started_at).getTime() -
          new Date(a.started_at).getTime()
      );

      setSessions(allSessions.slice(0, 5));
    } catch {
      newErrors.push("Une erreur inattendue est survenue.");
    } finally {
      setErrors(newErrors);
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard(true);
  }, [loadDashboard]);
  
  const refreshRecentAlerts = useCallback(async () => {
    try {
      const result = await getAlerts({
        skip: 0,
        limit: 5,
      });

      setAlerts(result.items);
    } catch (error) {
      console.error(
        "Impossible d'actualiser les alertes du Dashboard :",
        error
      );
    }
  }, []);

  useEffect(() => {
    // Ne rien faire avant la première connexion.
    if (connectionVersion === 0 && !lastAlert) return;

    void refreshRecentAlerts();
  }, [lastAlert, connectionVersion, refreshRecentAlerts]);

  const activeModel = models.find((model) => model.is_active);

  const monitoringCollectors = collectors.filter(
    (collector) => collector.status === "MONITORING"
  ).length;

  const trainingCollectors = collectors.filter(
    (collector) => collector.status === "TRAINING"
  ).length;

  const onlineCollectors = collectors.filter(
    (collector) =>
      collector.status === "IDLE" ||
      collector.status === "MONITORING" ||
      collector.status === "TRAINING"
  ).length;

  return (
    <section className="space-y-6">
      {/* En-tête */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Vue générale
          </h1>

          <p className="mt-1 text-sm text-slate-400">
            État global de votre système de détection d'anomalies réseau.
          </p>
        </div>

        <button
          onClick={() => void loadDashboard(false)}
          disabled={refreshing || loading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />
          Actualiser
        </button>
      </div>

      {/* Erreurs partielles */}
      {errors.length > 0 && (
        <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-amber-400">
            <AlertTriangle size={17} />
            Certaines données ne sont pas disponibles
          </div>

          <ul className="mt-2 list-inside list-disc space-y-1 text-xs text-slate-400">
            {errors.map((error, index) => (
              <li key={index}>{error}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Indicateurs principaux */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {/* Backend */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">Backend</p>
            <Server size={20} className="text-blue-400" />
          </div>

          <div className="mt-3 flex items-center gap-2">
            {backendStatus === "online" ? (
              <CircleCheck size={22} className="text-emerald-400" />
            ) : backendStatus === "offline" ? (
              <CircleX size={22} className="text-red-400" />
            ) : (
              <Activity size={22} className="text-amber-400" />
            )}

            <p className="text-xl font-bold text-white">
              {backendStatus === "online"
                ? "Connecté"
                : backendStatus === "offline"
                  ? "Indisponible"
                  : "Vérification"}
            </p>
          </div>
        </div>

        {/* Collecteurs */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">Collecteurs</p>
            <RadioTower size={20} className="text-blue-400" />
          </div>

          <p className="mt-3 text-3xl font-bold text-white">
            {loading ? "—" : collectors.length}
          </p>

          <p className="mt-1 text-xs text-slate-500">
            {onlineCollectors} disponibles ou actifs
          </p>
        </div>

        {/* Surveillance */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">Surveillance active</p>
            <Wifi size={20} className="text-emerald-400" />
          </div>

          <p className="mt-3 text-3xl font-bold text-white">
            {loading ? "—" : monitoringCollectors}
          </p>

          <p className="mt-1 text-xs text-slate-500">
            {trainingCollectors} en apprentissage
          </p>
        </div>

        {/* Modèle actif */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">Modèle actif</p>
            <BrainCircuit size={20} className="text-purple-400" />
          </div>

          {loading ? (
            <p className="mt-3 text-lg text-slate-500">Chargement...</p>
          ) : activeModel ? (
            <>
              <p className="mt-3 truncate text-lg font-bold text-white">
                {activeModel.name}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {activeModel.algorithm} · {activeModel.version}
              </p>
            </>
          ) : (
            <p className="mt-3 text-sm text-amber-400">
              Aucun modèle actif
            </p>
          )}
        </div>
      </div>

      {/* Collecteurs */}
      <div className="rounded-xl border border-slate-800 bg-slate-900">
        <div className="flex items-center justify-between border-b border-slate-800 p-5">
          <div>
            <h2 className="font-semibold text-white">
              État des collecteurs
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Statut et dernière activité connue.
            </p>
          </div>

          <Link
            to="/collectors"
            className="text-sm text-blue-400 hover:text-blue-300"
          >
            Voir tout
          </Link>
        </div>

        {loading ? (
          <p className="p-5 text-sm text-slate-500">
            Chargement des collecteurs...
          </p>
        ) : collectors.length === 0 ? (
          <p className="p-5 text-sm text-slate-500">
            Aucun collecteur enregistré.
          </p>
        ) : (
          <div className="divide-y divide-slate-800">
            {collectors.map((collector) => (
              <div
                key={collector.id}
                className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="font-medium text-white">
                    {collector.name}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    {collector.hostname || "Hôte inconnu"}
                    {" · "}
                    {collector.current_interface || "Aucune interface"}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    Dernière activité : {formatDate(collector.last_seen_at)}
                  </p>
                </div>

                <span
                  className={`w-fit rounded-full px-3 py-1 text-xs font-medium ${getCollectorStatusStyle(
                    collector.status
                  )}`}
                >
                  {collector.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Alertes et sessions */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        {/* Alertes récentes */}
        <div className="rounded-xl border border-slate-800 bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-800 p-5">
            <div>
              <h2 className="font-semibold text-white">
                Alertes récentes
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Les cinq dernières alertes retournées par l'API.
              </p>
            </div>

            <Link
              to="/alerts"
              className="text-sm text-blue-400 hover:text-blue-300"
            >
              Historique
            </Link>
          </div>

          {loading ? (
            <p className="p-5 text-sm text-slate-500">
              Chargement des alertes...
            </p>
          ) : alerts.length === 0 ? (
            <p className="p-5 text-sm text-slate-500">
              Aucune alerte récente.
            </p>
          ) : (
            <div className="divide-y divide-slate-800">
              {alerts.map((alert) => (
                <Link
                  key={alert.id}
                  to={`/alerts/${alert.id}`}
                  className="block p-4 transition hover:bg-slate-800/40"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-medium ${getClassStyle(
                        alert.predicted_class
                      )}`}
                    >
                      {alert.predicted_class}
                    </span>

                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-medium ${getSeverityStyle(
                        alert.severity
                      )}`}
                    >
                      {alert.severity}
                    </span>
                  </div>

                  <p className="mt-2 text-sm text-slate-300">
                    {alert.src_ip || "IP inconnue"}
                    {" → "}
                    {alert.dst_ip || "IP inconnue"}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    {formatDate(alert.detected_at)}
                  </p>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Sessions récentes */}
        <div className="rounded-xl border border-slate-800 bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-800 p-5">
            <div>
              <h2 className="font-semibold text-white">
                Sessions récentes
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Dernières sessions de capture connues.
              </p>
            </div>

            <Link
              to="/collectors"
              className="text-sm text-blue-400 hover:text-blue-300"
            >
              Collecteurs
            </Link>
          </div>

          {loading ? (
            <p className="p-5 text-sm text-slate-500">
              Chargement des sessions...
            </p>
          ) : sessions.length === 0 ? (
            <p className="p-5 text-sm text-slate-500">
              Aucune session disponible.
            </p>
          ) : (
            <div className="divide-y divide-slate-800">
              {sessions.map((session) => (
                <div key={session.id} className="p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-medium text-white">
                      Session #{session.id}
                    </p>

                    <span className="rounded-full bg-slate-800 px-2.5 py-1 text-xs text-slate-300">
                      {session.mode}
                    </span>
                  </div>

                  <p className="mt-1 text-xs text-slate-400">
                    {session.collectorName}
                    {" · "}
                    {session.interface_name}
                  </p>

                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                    <span>
                      {session.flows_received} flows reçus
                    </span>

                    <span>
                      {formatDate(session.started_at)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
