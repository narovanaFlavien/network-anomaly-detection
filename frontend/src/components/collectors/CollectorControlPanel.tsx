
import { useCallback, useEffect, useState } from "react";
import {
  Play,
  Square,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Clock,
  LoaderCircle,
} from "lucide-react";
import { Link } from "react-router";

import {
  createCollectorCommand,
  getCollectorCommands,
} from "../../services/collectorCommandService";

import type { CollectorCommand } from "../../types/collectorCommand";
import type { CollectorStatus } from "../../types/collector";

interface Props {
  collectorId: number;
  collectorStatus: CollectorStatus;
}

const commandStatusConfig = {
  PENDING: {
    label: "En attente",
    className: "text-amber-400 bg-amber-500/10",
  },
  PROCESSING: {
    label: "En cours",
    className: "text-blue-400 bg-blue-500/10",
  },
  COMPLETED: {
    label: "Terminée",
    className: "text-emerald-400 bg-emerald-500/10",
  },
  FAILED: {
    label: "Échouée",
    className: "text-red-400 bg-red-500/10",
  },
};

export default function CollectorControlPanel({
  collectorId,
  collectorStatus,
}: Props) {
  const [interfaceName, setInterfaceName] = useState("");
  const [commands, setCommands] = useState<CollectorCommand[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCommands = useCallback(async () => {
    try {
      const data = await getCollectorCommands(collectorId);
      setCommands(data);
    } catch {
      setError("Impossible de récupérer l'historique des commandes.");
    } finally {
      setLoading(false);
    }
  }, [collectorId]);

  useEffect(() => {
    void loadCommands();

    const intervalId = window.setInterval(() => {
      void loadCommands();
    }, 3000);

    return () => window.clearInterval(intervalId);
  }, [loadCommands]);

  const hasPendingCommand = commands.some(
    (command) =>
      command.status === "PENDING" ||
      command.status === "PROCESSING"
  );

  const canStart =
    collectorStatus === "IDLE" ||
    collectorStatus === "STOPPED";

  const canStop = collectorStatus === "MONITORING";
  const canStopTraining = collectorStatus === "TRAINING";

  async function sendCommand(
    command:
        | "START_MONITORING"
        | "STOP_MONITORING"
        | "START_TRAINING"
        | "STOP_TRAINING"
    ) {
    try {
        setSending(true);
        setError(null);

        const isStartCommand =
        command === "START_MONITORING" ||
        command === "START_TRAINING";

        await createCollectorCommand(collectorId, {
        command,
        payload: isStartCommand
            ? { interface_name: interfaceName.trim() }
            : null,
        });

        await loadCommands();
    } catch (err: unknown) {
        const message =
        typeof err === "object" &&
        err !== null &&
        "response" in err
            ? (
                err as {
                response?: {
                    data?: { detail?: string };
                };
                }
            ).response?.data?.detail
            : undefined;

        setError(
        message || "Impossible d'envoyer la commande au backend."
        );
    } finally {
        setSending(false);
    }
    }

  return (
    <div className="space-y-5">
      {/* Commandes de surveillance */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h3 className="font-semibold text-white">
          Contrôle de la surveillance
        </h3>

        <p className="mt-1 text-sm text-slate-400">
          Démarrez ou arrêtez la capture du trafic réseau.
        </p>

        {canStart && (
          <div className="mt-4 space-y-3">
            <label className="block text-sm text-slate-300">
              Interface réseau
            </label>

            <input
              type="text"
              value={interfaceName}
              onChange={(e) => setInterfaceName(e.target.value)}
              placeholder="Exemple : Wi-Fi"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-blue-500"
            />

            <p className="text-xs text-slate-500">
              Saisissez le nom exact de l'interface réseau disponible
              sur la machine du collecteur.
            </p>
          </div>
        )}

        <div className="mt-4 flex flex-wrap gap-3">
          <button
            onClick={() => void sendCommand("START_MONITORING")}
            disabled={
              !canStart ||
              !interfaceName.trim() ||
              sending ||
              hasPendingCommand
            }
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {sending ? (
              <LoaderCircle size={16} className="animate-spin" />
            ) : (
              <Play size={16} />
            )}
            Démarrer
          </button>

          <button
            onClick={() => void sendCommand("STOP_MONITORING")}
            disabled={
              !canStop || sending || hasPendingCommand
            }
            className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Square size={16} />
            Arrêter
          </button>
        </div>

        {!canStart && !canStop && (
          <p className="mt-3 text-xs text-slate-500">
            Le collecteur doit être disponible pour démarrer une
            surveillance, ou en surveillance pour pouvoir l'arrêter.
          </p>
        )}

        {hasPendingCommand && (
          <p className="mt-3 text-xs text-amber-400">
            Une commande est déjà en attente ou en cours d'exécution.
          </p>
        )}

        {error && (
          <div className="mt-4 flex items-center gap-2 text-sm text-red-400">
            <AlertCircle size={16} />
            {error}
          </div>
        )}
      </div>
       {/* Commandes d'apprentissage */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-2">
            <h3 className="font-semibold text-white">
            Contrôle de la collecte pour l'apprentissage
            </h3>
        </div>

        <p className="mt-1 text-sm text-slate-400">
            Capturez le trafic réseau normal afin de constituer un dataset
            personnalisé pour entraîner un modèle d'IA.
        </p>

        {canStart && (
            <div className="mt-4">
            <label className="block text-sm text-slate-300">
                Interface réseau
            </label>

            <input
                type="text"
                value={interfaceName}
                onChange={(e) => setInterfaceName(e.target.value)}
                placeholder="Exemple : Wi-Fi"
                className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-purple-500"
            />

            <p className="mt-2 text-xs text-slate-500">
                Utilisez le nom exact de l'interface réseau du collecteur.
            </p>
            </div>
        )}

        <div className="mt-4 flex flex-wrap gap-3">
            <button
            onClick={() => void sendCommand("START_TRAINING")}
            disabled={
                !canStart ||
                !interfaceName.trim() ||
                sending ||
                hasPendingCommand
            }
            className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-purple-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
            {sending ? (
                <LoaderCircle size={16} className="animate-spin" />
            ) : (
                <Play size={16} />
            )}
            Démarrer la collecte
            </button>

            <button
            onClick={() => void sendCommand("STOP_TRAINING")}
            disabled={
                !canStopTraining ||
                sending ||
                hasPendingCommand
            }
            className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
            <Square size={16} />
            Arrêter la collecte
            </button>
        </div>

        {collectorStatus === "TRAINING" && (
            <p className="mt-3 text-xs text-purple-400">
            Le collecteur est actuellement en mode apprentissage.
            Les flows capturés alimentent la session de collecte.
            </p>
        )}

        {!canStart && !canStopTraining && (
            <p className="mt-3 text-xs text-slate-500">
            Le collecteur doit être disponible pour démarrer une collecte
            d'apprentissage.
            </p>
        )}
        </div> 
      {/* Historique des commandes */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center justify-between gap-3">
          <h3 className="font-semibold text-white">
            Historique des commandes
          </h3>

          <button
            onClick={() => void loadCommands()}
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
            aria-label="Actualiser les commandes"
          >
            <RefreshCw size={16} />
          </button>
        </div>

        {loading ? (
          <div className="flex items-center gap-2 py-5 text-sm text-slate-400">
            <RefreshCw size={16} className="animate-spin" />
            Chargement...
          </div>
        ) : commands.length === 0 ? (
          <p className="py-5 text-sm text-slate-500">
            Aucune commande envoyée.
          </p>
        ) : (
          <div className="mt-4 space-y-3">
            {commands.map((command) => {
              const status = commandStatusConfig[command.status];

              return (
                <div
                  key={command.id}
                  className="rounded-lg border border-slate-800 bg-slate-950/50 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium text-white">
                        {command.command}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Commande #{command.id}
                      </p>
                    </div>

                    <span
                      className={`rounded-full px-3 py-1 text-xs font-medium ${status.className}`}
                    >
                      {status.label}
                    </span>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-500">
                    <span className="flex items-center gap-1.5">
                      <Clock size={13} />
                      {new Date(command.created_at).toLocaleString("fr-FR")}
                    </span>

                    {command.executed_at && (
                      <span className="flex items-center gap-1.5">
                        <CheckCircle2 size={13} />
                        Exécutée le{" "}
                        {new Date(command.executed_at).toLocaleString("fr-FR")}
                      </span>
                    )}
                  </div>

                  {command.error_message && (
                    <p className="mt-3 text-xs text-red-400">
                      {command.error_message}
                    </p>
                  )}

                  {command.result && (
                    <details className="mt-3">
                      <summary className="cursor-pointer text-xs text-blue-400">
                        Voir le résultat
                      </summary>
                      <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-300">
                        {JSON.stringify(command.result, null, 2)}
                      </pre>
                      {typeof command.result.training_run_id === "number" && (
                        <Link
                            to={`/training/${command.result.training_run_id}`}
                            className="mt-3 inline-flex items-center gap-2 text-xs text-purple-400 hover:text-purple-300"
                        >
                            Voir le traitement d'apprentissage
                        </Link>
                        )}
                    </details>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
