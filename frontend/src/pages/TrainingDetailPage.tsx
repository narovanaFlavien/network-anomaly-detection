
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import {
  ArrowLeft,
  RefreshCw,
  Database,
  BrainCircuit,
  ChartNoAxesCombined,
  Save,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";

import {
  getTrainingRun,
  prepareDataset,
  trainModel,
  evaluateModel,
  registerTrainingModel,
} from "../services/trainingService";

import type {
  TrainingRun,
  PrepareDatasetResult,
  TrainResult,
  EvaluationResult,
  RegisterModelResult,
} from "../types/training";

export default function TrainingDetailPage() {
  const { runId } = useParams<{ runId: string }>();

  const [run, setRun] = useState<TrainingRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [prepared, setPrepared] =
    useState<PrepareDatasetResult | null>(null);

  const [trained, setTrained] =
    useState<TrainResult | null>(null);

  const [evaluation, setEvaluation] =
    useState<EvaluationResult | null>(null);

  const [registered, setRegistered] =
    useState<RegisterModelResult | null>(null);

  const loadRun = useCallback(async () => {
    if (!runId || !/^\d+$/.test(runId)) {
      setError("Identifiant de session invalide.");
      setLoading(false);
      return;
    }

    try {
      setError(null);
      const data = await getTrainingRun(Number(runId));
      setRun(data);
    } catch {
      setError("Impossible de récupérer cette session.");
    } finally {
      setLoading(false);
    }
  }, [runId]);

  useEffect(() => {
    void loadRun();
  }, [loadRun]);

  async function executeAction<T>(
    action: () => Promise<T>,
    onSuccess: (result: T) => void,
    message: string,
  ) {
    try {
      setBusy(true);
      setError(null);
      setSuccess(null);

      const result = await action();

      onSuccess(result);
      setSuccess(message);

      await loadRun();
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setError(
        typeof detail === "string"
          ? detail
          : "L'opération a échoué.",
      );
    } finally {
      setBusy(false);
    }
  }

  function handlePrepare() {
    if (!run) return;

    void executeAction(
      () => prepareDataset(run.id),
      setPrepared,
      "Dataset préparé avec succès.",
    );
  }

  function handleTrain() {
    if (!run) return;

    void executeAction(
      () => trainModel(run.id),
      setTrained,
      "Entraînement terminé. L'évaluation est maintenant disponible.",
    );
  }

  function handleEvaluate() {
    if (!run) return;

    void executeAction(
      () => evaluateModel(run.id),
      setEvaluation,
      "Évaluation terminée.",
    );
  }

  function handleRegister() {
    if (!run) return;

    const confirmed = window.confirm(
      "Enregistrer ce modèle dans le registre ?",
    );

    if (!confirmed) return;

    void executeAction(
      () => registerTrainingModel(run.id),
      setRegistered,
      "Modèle enregistré dans le registre.",
    );
  }

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <RefreshCw className="animate-spin" />
      </div>
    );
  }

  if (error && !run) {
    return (
      <div className="space-y-4">
        <p className="text-red-400">{error}</p>
        <Link to="/training" className="text-blue-400">
          Retour aux apprentissages
        </Link>
      </div>
    );
  }

  if (!run) return null;

  const canPrepare = run.status === "READY";
  const canTrain = run.status === "READY" && prepared !== null;
  const canEvaluate = run.status === "EVALUATING";
  const canRegister =
    ["COMPLETED", "REJECTED"].includes(run.status) &&
    run.model_id === null;

  const metrics = evaluation ?? run.metrics;

  return (
    <section className="space-y-6">
      <Link
        to="/training"
        className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white"
      >
        <ArrowLeft size={17} />
        Retour aux apprentissages
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Apprentissage #{run.id}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Session de capture #{run.capture_session_id}
          </p>
        </div>

        <button
          onClick={() => void loadRun()}
          disabled={busy}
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

      {success && (
        <div className="flex items-center gap-2 rounded-lg border border-green-500/20 bg-green-500/10 p-4 text-sm text-green-400">
          <CheckCircle2 size={18} />
          {success}
        </div>
      )}

      {/* Informations de la session */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-sm text-slate-500">Statut</p>
          <p className="mt-2 font-semibold text-white">{run.status}</p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-sm text-slate-500">Flows collectés</p>
          <p className="mt-2 text-2xl font-bold text-white">
            {run.total_flows}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-sm text-slate-500">Flows normaux</p>
          <p className="mt-2 text-2xl font-bold text-green-400">
            {run.normal_flows}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <p className="text-sm text-slate-500">Modèle associé</p>
          <p className="mt-2 text-2xl font-bold text-white">
            {run.model_id ? `#${run.model_id}` : "—"}
          </p>
        </div>
      </div>

      {/* Étape 1 : préparation */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-3">
          <Database className="text-blue-400" size={22} />
          <div>
            <h2 className="font-semibold text-white">
              1. Préparation du dataset
            </h2>
            <p className="text-sm text-slate-400">
              Fusion, nettoyage, déduplication et séparation train/test.
            </p>
          </div>
        </div>

        <button
          onClick={handlePrepare}
          disabled={!canPrepare || busy}
          className="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-500 disabled:opacity-40"
        >
          {busy ? "Traitement..." : "Préparer le dataset"}
        </button>

        {prepared && (
          <div className="mt-5 space-y-3">
            <p className="font-medium text-green-400">
              Dataset préparé
            </p>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg bg-slate-950 p-3">
                <p className="text-xs text-slate-500">Flows totaux</p>
                <p className="mt-1 text-lg text-white">
                  {prepared.total_flows}
                </p>
              </div>

              <div className="rounded-lg bg-slate-950 p-3">
                <p className="text-xs text-slate-500">
                  Doublons supprimés
                </p>
                <p className="mt-1 text-lg text-white">
                  {prepared.duplicates_removed}
                </p>
              </div>

              <div className="rounded-lg bg-slate-950 p-3">
                <p className="text-xs text-slate-500">Train / Test</p>
                <p className="mt-1 text-lg text-white">
                  {prepared.train_samples} / {prepared.test_samples}
                </p>
              </div>
            </div>

            <div>
              <p className="mb-2 text-sm text-slate-400">
                Répartition des classes
              </p>

              <div className="flex flex-wrap gap-2">
                {Object.entries(prepared.class_distribution).map(
                  ([label, count]) => (
                    <span
                      key={label}
                      className="rounded-lg bg-slate-800 px-3 py-2 text-sm text-slate-300"
                    >
                      {label} : {count}
                    </span>
                  ),
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Étape 2 : entraînement */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-3">
          <BrainCircuit className="text-violet-400" size={22} />
          <div>
            <h2 className="font-semibold text-white">
              2. Entraînement Extra Trees
            </h2>
            <p className="text-sm text-slate-400">
              Entraînement local du classificateur et sauvegarde des artefacts.
            </p>
          </div>
        </div>

        {!prepared && (
          <p className="mt-3 text-xs text-amber-400">
            Prépare d'abord le dataset pour activer cette étape.
          </p>
        )}

        <button
          onClick={handleTrain}
          disabled={!canTrain || busy}
          className="mt-4 rounded-lg bg-violet-600 px-4 py-2 text-sm text-white hover:bg-violet-500 disabled:opacity-40"
        >
          Lancer l'entraînement
        </button>

        {trained && (
          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Échantillons train", trained.training_samples],
              ["Échantillons test", trained.test_samples],
              ["Features transformées", trained.transformed_features],
              ["Temps", `${trained.training_time_seconds} s`],
            ].map(([label, value]) => (
              <div key={String(label)} className="rounded-lg bg-slate-950 p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className="mt-1 text-lg text-white">{value}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Étape 3 : évaluation */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-3">
          <ChartNoAxesCombined className="text-amber-400" size={22} />
          <div>
            <h2 className="font-semibold text-white">
              3. Évaluation du modèle
            </h2>
            <p className="text-sm text-slate-400">
              Calcul des métriques sur les données de test.
            </p>
          </div>
        </div>

        <button
          onClick={handleEvaluate}
          disabled={!canEvaluate || busy}
          className="mt-4 rounded-lg bg-amber-600 px-4 py-2 text-sm text-white hover:bg-amber-500 disabled:opacity-40"
        >
          Évaluer le modèle
        </button>

        {metrics && (
          <div className="mt-5 space-y-5">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {[
                ["Accuracy", metrics.accuracy],
                ["Precision macro", metrics.precision_macro],
                ["Recall macro", metrics.recall_macro],
                ["F1 macro", metrics.f1_macro],
                ["F1 pondéré", metrics.f1_weighted],
              ].map(([label, value]) => (
                <div key={String(label)} className="rounded-lg bg-slate-950 p-3">
                  <p className="text-xs text-slate-500">{label}</p>
                  <p className="mt-1 text-lg font-semibold text-white">
                    {typeof value === "number"
                      ? `${(value * 100).toFixed(2)} %`
                      : "—"}
                  </p>
                </div>
              ))}
            </div>

            {"accepted" in metrics && (
              <div
                className={`rounded-lg p-4 text-sm ${
                  metrics.accepted
                    ? "bg-green-500/10 text-green-400"
                    : "bg-red-500/10 text-red-400"
                }`}
              >
                {metrics.accepted
                  ? "Le modèle respecte les critères d'acceptation du backend."
                  : "Le modèle ne respecte pas les critères d'acceptation du backend."}
              </div>
            )}

            {"confusion_matrix" in metrics &&
              metrics.confusion_matrix && (
                <div>
                  <h3 className="mb-3 font-medium text-white">
                    Matrice de confusion
                  </h3>

                  <div className="overflow-x-auto">
                    <table className="w-full text-center text-sm">
                      <thead>
                        <tr>
                          <th className="p-3 text-slate-500">Réel / Prédit</th>
                          {metrics.confusion_matrix.labels.map((label) => (
                            <th key={label} className="p-3 text-slate-300">
                              {label}
                            </th>
                          ))}
                        </tr>
                      </thead>

                      <tbody>
                        {metrics.confusion_matrix.values.map((row, i) => (
                          <tr key={i} className="border-t border-slate-800">
                            <th className="p-3 text-left text-slate-300">
                              {metrics.confusion_matrix.labels[i]}
                            </th>
                            {row.map((value, j) => (
                              <td key={j} className="p-3 text-white">
                                {value}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
          </div>
        )}
      </div>

      {/* Étape 4 : enregistrement */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-3">
          <Save className="text-green-400" size={22} />
          <div>
            <h2 className="font-semibold text-white">
              4. Enregistrement dans le registre
            </h2>
            <p className="text-sm text-slate-400">
              Enregistrer le résultat de l'entraînement dans les modèles IA.
            </p>
          </div>
        </div>

        {run.model_id ? (
          <p className="mt-4 text-sm text-green-400">
            Ce run est déjà associé au modèle #{run.model_id}.
          </p>
        ) : (
          <button
            onClick={handleRegister}
            disabled={!canRegister || busy}
            className="mt-4 rounded-lg bg-green-600 px-4 py-2 text-sm text-white hover:bg-green-500 disabled:opacity-40"
          >
            Enregistrer le modèle
          </button>
        )}

        {registered && (
          <div className="mt-4 rounded-lg bg-slate-950 p-4 text-sm text-green-400">
            <p>{registered.message}</p>
            <p className="mt-1">
              Modèle #{registered.model_id} · {registered.version} · {registered.status}
            </p>
            <Link
              to={`/models/${registered.model_id}`}
              className="mt-3 inline-block text-blue-400 hover:underline"
            >
              Consulter le modèle
            </Link>
          </div>
        )}
      </div>

      {run.error_message && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-4">
          <p className="text-sm font-medium text-red-400">
            Erreur signalée par le backend
          </p>
          <p className="mt-2 text-sm text-slate-300">
            {run.error_message}
          </p>
        </div>
      )}
    </section>
  );
}
