
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router";
import {
  RefreshCw,
  BrainCircuit,
  Eye,
  AlertCircle,
} from "lucide-react";

import { getTrainingRuns } from "../services/trainingService";
import type { TrainingRun } from "../types/training";

const statusStyles: Record<string, string> = {
  COLLECTING: "bg-blue-500/10 text-blue-400",
  READY: "bg-emerald-500/10 text-emerald-400",
  TRAINING: "bg-violet-500/10 text-violet-400",
  EVALUATING: "bg-amber-500/10 text-amber-400",
  COMPLETED: "bg-green-500/10 text-green-400",
  REJECTED: "bg-red-500/10 text-red-400",
  FAILED: "bg-red-500/10 text-red-400",
};

function formatDate(value: string | null) {
  if (!value) return "—";
  return new Date(value).toLocaleString("fr-FR");
}

export default function TrainingPage() {
  const [runs, setRuns] = useState<TrainingRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadRuns = useCallback(async () => {
    try {
      setError(null);
      const data = await getTrainingRuns();
      setRuns(data);
    } catch {
      setError("Impossible de récupérer les sessions d'apprentissage.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRuns();
  }, [loadRuns]);

  const collecting = runs.filter(
    (run) => run.status === "COLLECTING",
  ).length;

  const completed = runs.filter(
    (run) => run.status === "COMPLETED",
  ).length;

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Apprentissage personnalisé
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Suivi des entraînements et des modèles personnalisés.
          </p>
        </div>

        <button
          onClick={() => void loadRuns()}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800"
        >
          <RefreshCw size={16} />
          Actualiser
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <p className="text-sm text-slate-400">Total des sessions</p>
          <p className="mt-2 text-3xl font-bold text-white">
            {runs.length}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <p className="text-sm text-slate-400">En collecte</p>
          <p className="mt-2 text-3xl font-bold text-blue-400">
            {collecting}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <p className="text-sm text-slate-400">Acceptées</p>
          <p className="mt-2 text-3xl font-bold text-green-400">
            {completed}
          </p>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900">
        <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-4">
          <BrainCircuit size={19} className="text-violet-400" />
          <h2 className="font-semibold text-white">
            Historique des apprentissages
          </h2>
        </div>

        {loading ? (
          <div className="flex justify-center py-16 text-slate-400">
            <RefreshCw className="animate-spin" />
          </div>
        ) : runs.length === 0 ? (
          <div className="py-16 text-center">
            <BrainCircuit
              size={35}
              className="mx-auto text-slate-600"
            />
            <p className="mt-3 text-slate-300">
              Aucun apprentissage disponible.
            </p>
            <p className="mt-1 text-sm text-slate-500">
              Les sessions apparaîtront ici après une capture en mode TRAINING.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-950/60 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-4">Session</th>
                  <th className="px-5 py-4">Statut</th>
                  <th className="px-5 py-4">Flows</th>
                  <th className="px-5 py-4">Flows normaux</th>
                  <th className="px-5 py-4">Début</th>
                  <th className="px-5 py-4">Modèle</th>
                  <th className="px-5 py-4">Détails</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-800">
                {runs.map((run) => (
                  <tr
                    key={run.id}
                    className="transition hover:bg-slate-800/40"
                  >
                    <td className="px-5 py-4 font-medium text-white">
                      Run #{run.id}
                    </td>

                    <td className="px-5 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs ${
                          statusStyles[run.status] ??
                          "bg-slate-700 text-slate-300"
                        }`}
                      >
                        {run.status}
                      </span>
                    </td>

                    <td className="px-5 py-4 text-slate-300">
                      {run.total_flows}
                    </td>

                    <td className="px-5 py-4 text-slate-300">
                      {run.normal_flows}
                    </td>

                    <td className="px-5 py-4 text-slate-400">
                      {formatDate(run.started_at)}
                    </td>

                    <td className="px-5 py-4 text-slate-300">
                      {run.model_id ? `#${run.model_id}` : "—"}
                    </td>

                    <td className="px-5 py-4">
                      <Link
                        to={`/training/${run.id}`}
                        className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800"
                      >
                        <Eye size={14} />
                        Consulter
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
