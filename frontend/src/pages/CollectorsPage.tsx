import { ChevronDown, ChevronUp } from "lucide-react";
import CollectorSessionsPanel from "../components/collectors/CollectorSessionsPanel";
import { useCallback, useEffect, useState } from "react";
import {
    RadioTower,
    RefreshCw,
    Server,
    Wifi,
    Clock,
    AlertCircle,
} from "lucide-react";

import { getCollectors } from "../services/collectorService";
import type { Collector, CollectorStatus } from "../types/collector";
import CollectorControlPanel from "../components/collectors/CollectorControlPanel";

const statusConfig: Record<
    CollectorStatus,
    { label: string; className: string }
> = {
    STOPPED: {
        label: "Arrêté",
        className: "bg-slate-500/10 text-slate-400",
    },
    IDLE: {
        label: "Disponible",
        className: "bg-blue-500/10 text-blue-400",
    },
    MONITORING: {
        label: "Surveillance",
        className: "bg-emerald-500/10 text-emerald-400",
    },
    TRAINING: {
        label: "Apprentissage",
        className: "bg-purple-500/10 text-purple-400",
    },
    ERROR: {
        label: "Erreur",
        className: "bg-red-500/10 text-red-400",
    },
};

function formatDate(date: string | null): string {
    if (!date) return "Jamais";

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
        return "Date inconnue";
    }

    return parsedDate.toLocaleString("fr-FR");
}

export default function CollectorsPage() {
    const [collectors, setCollectors] = useState<Collector[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [expandedCollectorId, setExpandedCollectorId] = useState<number | null>(null);

    const loadCollectors = useCallback(async () => {
        try {
            setError(null);

            const data = await getCollectors();
            setCollectors(data);
        } catch {
            setError(
                "Impossible de récupérer les collecteurs. Vérifiez que le backend est disponible."
            );
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        void loadCollectors();

        const intervalId = window.setInterval(() => {
            void loadCollectors();
        }, 3000);

        return () => window.clearInterval(intervalId);
    }, [loadCollectors]);

    return (
        <section className="space-y-6">
            {/* En-tête */}
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                    <h1 className="text-2xl font-bold text-white">
                        Collecteurs réseau
                    </h1>

                    <p className="mt-1 text-sm text-slate-400">
                        Gérez les agents chargés de capturer le trafic réseau.
                    </p>
                </div>

                <button
                    onClick={() => void loadCollectors()}
                    disabled={loading}
                    className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    <RefreshCw
                        size={16}
                        className={loading ? "animate-spin" : ""}
                    />
                    Actualiser
                </button>
            </div>

            {/* Nombre de collecteurs */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <div className="flex items-center justify-between">
                        <p className="text-sm text-slate-400">
                            Total collecteurs
                        </p>
                        <Server size={20} className="text-blue-400" />
                    </div>

                    <p className="mt-3 text-3xl font-bold text-white">
                        {collectors.length}
                    </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <div className="flex items-center justify-between">
                        <p className="text-sm text-slate-400">
                            En surveillance
                        </p>
                        <RadioTower size={20} className="text-emerald-400" />
                    </div>

                    <p className="mt-3 text-3xl font-bold text-white">
                        {collectors.filter((c) => c.status === "MONITORING").length}
                    </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <div className="flex items-center justify-between">
                        <p className="text-sm text-slate-400">
                            En erreur
                        </p>
                        <AlertCircle size={20} className="text-red-400" />
                    </div>

                    <p className="mt-3 text-3xl font-bold text-white">
                        {collectors.filter((c) => c.status === "ERROR").length}
                    </p>
                </div>
            </div>

            {/* Contenu */}
            <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900">
                <div className="border-b border-slate-800 px-5 py-4">
                    <h2 className="font-semibold text-white">
                        Liste des collecteurs
                    </h2>
                </div>

                {loading ? (
                    <div className="flex items-center justify-center gap-3 py-16 text-slate-400">
                        <RefreshCw size={20} className="animate-spin" />
                        Chargement des collecteurs...
                    </div>
                ) : error ? (
                    <div className="flex flex-col items-center gap-3 px-5 py-12 text-center">
                        <AlertCircle size={32} className="text-red-400" />
                        <p className="text-sm text-red-400">{error}</p>

                        <button
                            onClick={() => void loadCollectors()}
                            className="rounded-lg bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-700"
                        >
                            Réessayer
                        </button>
                    </div>
                ) : collectors.length === 0 ? (
                    <div className="flex flex-col items-center gap-3 px-5 py-16 text-center">
                        <Server size={36} className="text-slate-600" />

                        <p className="font-medium text-slate-300">
                            Aucun collecteur enregistré
                        </p>

                        <p className="text-sm text-slate-500">
                            Aucun collecteur n'est actuellement présent dans la base de données.
                        </p>
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                            <thead className="bg-slate-950/60 text-xs uppercase text-slate-500">
                                <tr>
                                    <th className="px-5 py-4 font-medium">Collecteur</th>
                                    <th className="px-5 py-4 font-medium">Statut</th>
                                    <th className="px-5 py-4 font-medium">Interface</th>
                                    <th className="px-5 py-4 font-medium">Dernier contact</th>
                                    <th className="px-5 py-4 font-medium">Sessions</th>
                                </tr>
                            </thead>

                            <tbody className="divide-y divide-slate-800">
                                {collectors.map((collector) => {
                                    const status =
                                        statusConfig[collector.status] ?? {
                                            label: collector.status,
                                            className: "bg-slate-500/10 text-slate-400",
                                        };

                                    return (<>
                                        <tr
                                            key={collector.id}
                                            className="transition hover:bg-slate-800/40"
                                        >
                                            <td className="px-5 py-4">
                                                <div className="flex items-center gap-3">
                                                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-500/10">
                                                        <Server
                                                            size={19}
                                                            className="text-blue-400"
                                                        />
                                                    </div>

                                                    <div>
                                                        <p className="font-medium text-white">
                                                            {collector.name}
                                                        </p>

                                                        <p className="text-xs text-slate-500">
                                                            {collector.hostname || "Machine inconnue"}
                                                            {" · "}
                                                            ID #{collector.id}
                                                        </p>
                                                    </div>
                                                </div>
                                            </td>

                                            <td className="px-5 py-4">
                                                <span
                                                    className={`inline-flex rounded-full px-3 py-1 text-xs font-medium ${status.className}`}
                                                >
                                                    {status.label}
                                                </span>
                                            </td>

                                            <td className="px-5 py-4">
                                                <div className="flex items-center gap-2 text-slate-300">
                                                    <Wifi size={15} className="text-slate-500" />
                                                    {collector.current_interface || "Aucune"}
                                                </div>
                                            </td>

                                            <td className="px-5 py-4">
                                                <div className="flex items-center gap-2 text-slate-400">
                                                    <Clock size={15} className="text-slate-500" />
                                                    {formatDate(collector.last_seen_at)}
                                                </div>
                                            </td>
                                            <td className="px-5 py-4">
                                                <button
                                                    onClick={() =>
                                                    setExpandedCollectorId(
                                                        expandedCollectorId === collector.id
                                                        ? null
                                                        : collector.id
                                                    )
                                                    }
                                                    className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 transition hover:bg-slate-800"
                                                >
                                                    Sessions
                                                    {expandedCollectorId === collector.id ? (
                                                    <ChevronUp size={15} />
                                                    ) : (
                                                    <ChevronDown size={15} />
                                                    )}
                                                </button>
                                            </td>
                                            
                                        </tr>
                                        {expandedCollectorId === collector.id && (
                                            <tr key={`details-${collector.id}`}>
                                                <td colSpan={5} className="bg-slate-950/40 px-5 py-5">
                                                <div className="space-y-6">
                                                    <CollectorControlPanel
                                                    collectorId={collector.id}
                                                    collectorStatus={collector.status}
                                                    />

                                                    <CollectorSessionsPanel
                                                    collectorId={collector.id}
                                                    />
                                                </div>
                                                </td>
                                            </tr>
                                            )} 
                                        </>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </section>
    );
}
