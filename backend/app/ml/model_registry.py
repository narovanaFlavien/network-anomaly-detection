
from threading import RLock

from app.ml.model_loader import load_model_bundle
from app.ml.extra_trees_service import ExtraTreesService


class ModelRegistry:

    def __init__(self, confidence_threshold: float):
        self.confidence_threshold = confidence_threshold

        self._service: ExtraTreesService | None = None
        self._model_id: int | None = None

        self._lock = RLock()

    
    def prepare(self, artifact_path: str) -> ExtraTreesService:
        """
        Prépare un service sans modifier le modèle actif.
        """

        bundle = load_model_bundle(artifact_path)

        return ExtraTreesService(
            bundle=bundle,
            confidence_threshold=self.confidence_threshold,
        )

    def set_active(
        self,
        model_id: int,
        service: ExtraTreesService,
    ):
        """
        Remplace le service actif en mémoire.
        """

        with self._lock:
            self._service = service
            self._model_id = model_id


    def get_active(self):
        """
        Retourne ensemble le service ML et son model_id.
        """

        with self._lock:
            if self._service is None or self._model_id is None:
                raise RuntimeError(
                    "Aucun modèle n'est actuellement chargé."
                )

            return self._service, self._model_id

    @property
    def current_model_id(self) -> int | None:
        with self._lock:
            return self._model_id
