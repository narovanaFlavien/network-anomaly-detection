
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import {
  ArrowLeft,
  RefreshCw,
  AlertTriangle,
  Save,
  Network,
} from "lucide-react";

import { getAlertById, updateAlert } from "../services/alertService";
import type { Alert } from "../types/alert";

export default function AlertDetailPage() {
  const { alertId } = useParams<{ alertId: string }>();

  const [alert, setAlert] = useState<Alert | null>(null);
  const [status, setStatus] = useState("");
  const [severity, setSeverity] = useState("");
  const [message, setMessage] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  async function loadAlert() {
    if (!alertId || !/^\d+$/.test(alertId)) {
      setError("Identifiant d'alerte invalide.");
      setLoading(false);
      return;
    }

    try {
      setError(null);

      const data = await getAlertById(Number(alertId));

      setAlert(data);
      setStatus(data.status);
      setSeverity(data.severity);
      setMessage(data.message ?? "");
    } catch {
      setError("Impossible de récupérer cette alerte.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAlert();
  }, [alertId]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();

    if (!alert) return;

    try {
      setSaving(true);
      setError(null);
      setSuccess(false);

      const updated = await updateAlert(alert.id, {
        status,
        severity,
        message: message || null,
      });

      setAlert(updated);
      setSuccess(true);
    } catch {
      setError("La modification de l'alerte a échoué.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <RefreshCw className="animate-spin" />
      </div>
    );
  }

  if (error && !alert) {
    return (
      <div className="space-y-4">
        <p className="text-red-400">{error}</p>
        <Link to="/alerts" className="text-blue-400">
          Retour aux alertes
        </Link>
      </div>
    );
  }

  if (!alert) return null;

  return (
    <section className="space-y-6">
      <Link
        to="/alerts"
        className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white"
      >
        <ArrowLeft size={17} />
        Retour aux alertes
      </Link>

      <div>
        <h1 className="text-2xl font-bold text-white">
          Alerte #{alert.id}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Détectée le{" "}
          {new Date(alert.detected_at).toLocaleString("fr-FR")}
        </p>
      </div>

      {/* Résultat de détection */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="font-semibold text-white">
          Résultat de la détection
        </h2>

        <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="text-xs text-slate-500">Classe prédite</p>
            <p className="mt-2 font-semibold text-white">
              {alert.predicted_class}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Confiance ML</p>
            <p className="mt-2 font-semibold text-white">
              {alert.confidence === null
                ? "Non disponible"
                : `${(alert.confidence * 100).toFixed(2)} %`}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Gravité</p>
            <p className="mt-2 font-semibold text-white">
              {alert.severity}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Statut</p>
            <p className="mt-2 font-semibold text-white">
              {alert.status}
            </p>
          </div>
        </div>

        <div className="mt-5 rounded-lg bg-slate-950 p-4">
          <p className="text-xs text-slate-500">Message de détection</p>
          <p className="mt-2 text-sm text-slate-300">
            {alert.message || "Aucun message disponible."}
          </p>
        </div>
      </div>

      {/* Informations réseau */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center gap-2">
          <Network size={19} className="text-blue-400" />
          <h2 className="font-semibold text-white">
            Informations réseau
          </h2>
        </div>

        <div className="mt-5 grid gap-5 sm:grid-cols-2">
          <div>
            <p className="text-xs text-slate-500">Adresse source</p>
            <p className="mt-1 text-sm text-white">
              {alert.src_ip || "—"}:{alert.src_port ?? "—"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Adresse destination</p>
            <p className="mt-1 text-sm text-white">
              {alert.dst_ip || "—"}:{alert.dst_port ?? "—"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Protocole</p>
            <p className="mt-1 text-sm text-white">
              {alert.protocol || "—"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Session de capture</p>
            <p className="mt-1 text-sm text-white">
              {alert.session_id ?? "—"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">Modèle utilisé</p>
            <p className="mt-1 text-sm text-white">
              {alert.model_id ?? "—"}
            </p>
          </div>
        </div>
      </div>

      {/* Résumé du flow */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="font-semibold text-white">
          Résumé du flow
        </h2>

        <pre className="mt-4 max-h-96 overflow-auto rounded-lg bg-slate-950 p-4 text-xs text-slate-300">
          {JSON.stringify(alert.flow_summary ?? {}, null, 2)}
        </pre>
      </div>

      {/* Modification */}
      <form
        onSubmit={handleSave}
        className="space-y-5 rounded-xl border border-slate-800 bg-slate-900 p-5"
      >
        <h2 className="font-semibold text-white">
          Gestion de l'alerte
        </h2>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm text-slate-400">
              Statut
            </label>

            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
            >
              <option value="NEW">NEW</option>
              <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
              <option value="RESOLVED">RESOLVED</option>
              <option value="IGNORED">IGNORED</option>
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm text-slate-400">
              Gravité
            </label>

            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
            >
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
          </div>
        </div>

        <div>
          <label className="mb-2 block text-sm text-slate-400">
            Message
          </label>

          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            rows={4}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
            placeholder="Ajouter une observation..."
          />
        </div>

        {error && (
          <p className="text-sm text-red-400">{error}</p>
        )}

        {success && (
          <p className="text-sm text-emerald-400">
            Alerte mise à jour avec succès.
          </p>
        )}

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50"
        >
          <Save size={16} />
          {saving ? "Enregistrement..." : "Enregistrer les modifications"}
        </button>
      </form>
    </section>
  );
}
