
import { BarChart3, Info, Construction } from "lucide-react";

export default function StatisticsPage() {
  const unavailableFeatures = [
    {
      title: "Évolution des alertes",
      description:
        "Nécessite une API qui retourne le nombre d'alertes par intervalle de temps.",
    },
    {
      title: "Répartition des classes",
      description:
        "Nécessite une agrégation globale des alertes par classe prédite.",
    },
    {
      title: "Volume de trafic analysé",
      description:
        "Nécessite des statistiques globales sur les flows reçus et analysés.",
    },
    {
      title: "Tendances de détection",
      description:
        "Nécessite un historique agrégé pour comparer différentes périodes.",
    },
  ];

  return (
    <section className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">
          Statistiques
        </h1>

        <p className="mt-1 text-sm text-slate-400">
          Analyse historique et visualisation des activités réseau.
        </p>
      </div>

      <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-5">
        <div className="flex items-start gap-3">
          <Info className="mt-0.5 shrink-0 text-amber-400" size={21} />

          <div>
            <h2 className="font-semibold text-amber-300">
              Données statistiques non disponibles
            </h2>

            <p className="mt-2 text-sm leading-6 text-slate-400">
              Le backend actuel expose les listes de collecteurs,
              de sessions, de modèles et d'alertes. Il ne fournit pas
              encore les endpoints d'agrégation nécessaires pour
              produire des statistiques historiques fiables.
            </p>
          </div>
        </div>
      </div>

      <div>
        <h2 className="mb-4 font-semibold text-white">
          Statistiques prévues
        </h2>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {unavailableFeatures.map((feature) => (
            <div
              key={feature.title}
              className="rounded-xl border border-slate-800 bg-slate-900 p-5"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-medium text-white">
                  {feature.title}
                </h3>

                <BarChart3
                  size={19}
                  className="text-slate-500"
                />
              </div>

              <p className="mt-3 text-sm leading-6 text-slate-400">
                {feature.description}
              </p>

              <div className="mt-4 flex items-center gap-2 text-xs text-amber-400">
                <Construction size={14} />
                En attente d'une API backend
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-xs text-slate-500">
        Les statistiques seront activées lorsque les endpoints
        d'agrégation seront disponibles. Aucune donnée n'est simulée.
      </p>
    </section>
  );
}
