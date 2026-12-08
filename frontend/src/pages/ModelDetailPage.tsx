
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { ArrowLeft, RefreshCw, BrainCircuit } from "lucide-react";

import { getModels } from "../services/modelService";
import type { MLModel } from "../types/model";

export default function ModelDetailPage() {
  const { modelId } = useParams<{ modelId: string }>();

  const [model, setModel] = useState<MLModel | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadModel() {
    try {
      setLoading(true);
      setError(null);

      if (!modelId || !/^\d+$/.test(modelId)) {
        throw new Error("Identifiant invalide.");
      }

      const models = await getModels();

      const found = models.find(
        (item) => item.id === Number(modelId),
      );

      if (!found) {
        throw new Error("Modèle introuvable.");
      }

      setModel(found);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Impossible de charger le modèle.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadModel();
  }, [modelId]);

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <RefreshCw className="animate-spin" />
      </div>
    );
  }

  if (error || !model) {
    return (
      <div className="space-y-4">
        <p className="text-red-400">
          {error || "Modèle introuvable."}
        </p>
        <Link to="/models" className="text-blue-400">
          Retour aux modèles
        </Link>
      </div>
    );
  }

  return (
    <section className="space-y-6">
      <Link
        to="/models"
        className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white"
      >
        <ArrowLeft size={17} />
        Retour aux modèles
      </Link>

      <div>
        <div className="flex items-center gap-3">
          <BrainCircuit size={26} className="text-violet-400" />
          <h1 className="text-2xl font-bold text-white">
            {model.name}
          </h1>
        </div>

        <p className="mt-2 text-sm text-slate-400">
          Version {model.version}
        </p>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="font-semibold text-white">Informations générales</h2>

        <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[
            ["Identifiant", model.id],
            ["Algorithme", model.algorithm],
            ["Statut", model.status],
            ["Modèle par défaut", model.is_default ? "Oui" : "Non"],
            ["Modèle actif", model.is_active ? "Oui" : "Non"],
            ["Création", new Date(model.created_at).toLocaleString("fr-FR")],
            [
              "Dernière activation",
              model.activated_at
                ? new Date(model.activated_at).toLocaleString("fr-FR")
                : "Jamais",
            ],
          ].map(([label, value]) => (
            <div key={String(label)}>
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 text-sm text-white">{value}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="font-semibold text-white">Classes reconnues</h2>

        <div className="mt-4 flex flex-wrap gap-2">
          {model.classes.map((item) => (
            <span
              key={item}
              className="rounded-lg bg-slate-800 px-3 py-2 text-sm text-slate-300"
            >
              {item}
            </span>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="font-semibold text-white">
          Métriques et évaluation
        </h2>

        {model.metrics ? (
          <pre className="mt-4 max-h-125 overflow-auto rounded-lg bg-slate-950 p-4 text-xs text-slate-300">
            {JSON.stringify(model.metrics, null, 2)}
          </pre>
        ) : (
          <p className="mt-4 text-sm text-slate-500">
            Aucune métrique disponible pour ce modèle.
          </p>
        )}
      </div>
    </section>
  );
}
