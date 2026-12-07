
import numpy as np
import pandas as pd

from app.ml.model_loader import ModelBundle


class ExtraTreesService:

    def __init__(
        self,
        bundle: ModelBundle,
        confidence_threshold: float = 0.60,
    ):
        if not 0 < confidence_threshold <= 1:
            raise ValueError(
                "Le seuil de confiance doit être compris entre 0 et 1."
            )

        self.model = bundle.model
        # Pour une prédiction en temps réel sur un flow,
        # éviter la parallélisation multiprocessus.
        # self.model.set
        self.model.set_params(n_jobs=1)
        self.preprocessor = bundle.preprocessor
        self.raw_feature_names = bundle.raw_feature_names
        self.transformed_feature_names = (
            bundle.transformed_feature_names
        )
        self.classes = bundle.classes
        self.confidence_threshold = confidence_threshold

    def predict_flow(self, flow) -> dict:
        """
        Prépare un flow NFStream et prédit sa classe.
        """

        # 1. Récupérer les données
        if hasattr(flow, "model_dump"):
            flow_data = flow.model_dump()
        elif isinstance(flow, dict):
            flow_data = flow
        else:
            raise TypeError(
                "Le flow doit être un dictionnaire "
                "ou un objet Pydantic."
            )

        # 2. Construire le DataFrame avec les 46 features
        row = {
            feature: flow_data.get(feature)
            for feature in self.raw_feature_names
        }

        df = pd.DataFrame(
            [row],
            columns=self.raw_feature_names,
        )

        # 3. Toutes les features attendues sont numériques.
        # On conserve donc protocol et ip_version sous forme numérique.
        for column in self.raw_feature_names:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            )

        # 4. Remplacer les valeurs infinies par NaN.
        # Le préprocesseur effectuera ensuite l'imputation.
        df = df.replace(
            [np.inf, -np.inf],
            np.nan,
        )

        # 5. Appliquer le préprocesseur entraîné
        transformed = self.preprocessor.transform(df)

        # Vérifier le nombre de features transformées
        if transformed.shape[1] != len(
            self.transformed_feature_names
        ):
            raise ValueError(
                "Nombre de features transformées incorrect."
            )

        # Reconstruire un DataFrame avec les noms attendus
        # par le modèle Extra Trees.
        transformed_df = pd.DataFrame(
            transformed,
            columns=self.transformed_feature_names,
        )

        # 6. Calculer les probabilités
        probabilities = self.model.predict_proba(
            transformed_df
        )[0]

        probability_by_class = {
            class_name: float(probability)
            for class_name, probability in zip(
                self.classes,
                probabilities,
            )
        }

        # 7. Identifier la classe la plus probable
        best_class = max(
            probability_by_class,
            key=probability_by_class.get,
        )

        confidence = probability_by_class[best_class]

        # 8. Appliquer le seuil de confiance
        if confidence < self.confidence_threshold:
            predicted_class = "UNKNOWN"
        else:
            predicted_class = best_class

        return {
            "predicted_class": predicted_class,
            "raw_predicted_class": best_class,
            "confidence": confidence,
            "probabilities": probability_by_class,
        }
