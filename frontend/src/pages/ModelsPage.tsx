
import { useEffect, useState } from "react";
import { Link } from "react-router";
import {
  BrainCircuit,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Power,
  Eye,
} from "lucide-react";

import { getModels, activateModel } from "../services/modelService";
import type { MLModel } from "../types/model";

function formatDate(value: string | null) {
  if (!value) return "Jamais";

  return new Date(value).toLocaleString("fr-FR");
}

function formatMetric(value: unknown) {
  if (typeof value !== "number") return "—";

  return `${(value * 100).toFixed(2)} %`;
}

function ModelCard({
  model,
  onActivate,
  activating,
}: {
  model: MLModel;
  onActivate: (id: number) => void;
  activating: number | null;
}) {
  const metrics = model.metrics;

  return (
    <article className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-semibold text-white">
              {model.name}
            </h2>

            {model.is_default && (
              <span className="rounded-full bg-blue-500/10 px-2 py-1 text-xs text-blue-400">
                Par défaut
              </span>
            )}
          </div>

          <p className="mt-1 text-sm text-slate-400">
            Version {model.version}
          </p>
        </div>

        {model.is_active ? (
          <span className="flex items-center gap-1 rounded-full bg-green-500/10 px-3 py-1 text-xs text-green-400">
            <CheckCircle2 size={14} />
            Actif
          </span>
        ) : (
          <span className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-400">
            {model.status}
          </span>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4 text-sm">
        <div>
          <p className="text-xs text-slate-500">Algorithme</p>
          <p className="mt-1 text-white">{model.algorithm}</p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Statut</p>
          <p className="mt-1 text-white">{model.status}</p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Création</p>
          <p className="mt-1 text-slate-300">
            {formatDate(model.created_at)}
          </p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Dernière activation</p>
          <p className="mt-1 text-slate-300">
            {formatDate(model.activated_at)}
          </p>
        </div>
      </div>

      <div>
        <p className="mb-2 text-xs text-slate-500">Classes reconnues</p>

        <div className="flex flex-wrap gap-2">
          {model.classes.map((item) => (
            <span
              key={item}
              className="rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-300"
            >
              {item}
            </span>
          ))}
        </div>
      </div>

      <div>
        <p className="mb-3 text-xs text-slate-500">
          Performances disponibles
        </p>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ["Accuracy", metrics?.accuracy],
            ["Precision", metrics?.precision_macro],
            ["Recall", metrics?.recall_macro],
            ["F1-score", metrics?.f1_macro],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-lg bg-slate-950 p-3">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 font-semibold text-white">
                {formatMetric(value)}
              </p>
            </div>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap gap-2 border-t border-slate-800 pt-4">
        <Link
          to={`/models/${model.id}`}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300 hover:bg-slate-800"
        >
          <Eye size={16} />
          Détails
        </Link>

        {model.status === "READY" && !model.is_active && (
          <button
            onClick={() => onActivate(model.id)}
            disabled={activating !== null}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-3 py-2 text-sm text-white hover:bg-blue-500 disabled:opacity-50"
          >
            {activating === model.id ? (
              <RefreshCw size={16} className="animate-spin" />
            ) : (
              <Power size={16} />
            )}
            Activer
          </button>
        )}
      </div>
    </article>
  );
}

export default function ModelsPage() {
  const [models, setModels] = useState<MLModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [activating, setActivating] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function loadModels(isRefresh = false) {
    try {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);

      setError(null);

      const data = await getModels();
      setModels(data);
    } catch {
      setError("Impossible de récupérer les modèles.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    void loadModels();
  }, []);

  async function handleActivate(modelId: number) {
    const selected = models.find((model) => model.id === modelId);

    if (!selected) return;

    const confirmed = window.confirm(
      `Activer le modèle "${selected.name}" (${selected.version}) ?\n\nLe modèle actuellement actif sera remplacé.`,
    );

    if (!confirmed) return;

    try {
      setActivating(modelId);
      setError(null);
      setSuccess(null);

      const result = await activateModel(modelId);

      await loadModels(true);
      setSuccess(result.message);
    } catch (err) {
      setError("L'activation du modèle a échoué.");
    } finally {
      setActivating(null);
    }
  }

  const activeModel = models.find((model) => model.is_active);

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Modèles IA
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Gestion du registre des modèles Extra Trees.
          </p>
        </div>

        <button
          onClick={() => void loadModels(true)}
          disabled={refreshing}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />
          Actualiser
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg border border-green-500/20 bg-green-500/10 p-4 text-sm text-green-400">
          {success}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-20 text-slate-400">
          <RefreshCw className="animate-spin" />
        </div>
      ) : (
        <>
          {/* Modèle actif */}
          <div className="rounded-xl border border-violet-500/20 bg-violet-500/5 p-5">
            <div className="flex items-center gap-2 text-violet-400">
              <BrainCircuit size={20} />
              <h2 className="font-semibold">Modèle actuellement utilisé</h2>
            </div>

            {activeModel ? (
              <div className="mt-4">
                <p className="text-xl font-bold text-white">
                  {activeModel.name}
                </p>
                <p className="mt-1 text-sm text-slate-400">
                  Version {activeModel.version} · {activeModel.algorithm}
                </p>
              </div>
            ) : (
              <p className="mt-3 text-sm text-slate-400">
                Aucun modèle actif n'est signalé par le backend.
              </p>
            )}
          </div>

          {/* Liste */}
          <div>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-semibold text-white">
                Registre des modèles
              </h2>
              <span className="text-xs text-slate-500">
                {models.length} modèle(s)
              </span>
            </div>

            {models.length === 0 ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900 py-14 text-center text-sm text-slate-500">
                Aucun modèle disponible.
              </div>
            ) : (
              <div className="grid gap-4 xl:grid-cols-2">
                {models.map((model) => (
                  <ModelCard
                    key={model.id}
                    model={model}
                    onActivate={handleActivate}
                    activating={activating}
                  />
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
