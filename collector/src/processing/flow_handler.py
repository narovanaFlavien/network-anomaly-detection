
import logging
import math
from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4

logger = logging.getLogger(__name__)


class FlowHandler:
    """
    Transforme les objets NFlow de NFStream
    en dictionnaires Python exploitables.
    """

    def __init__(self, collector_id: str):
        self.collector_id = collector_id

        # Une session unique pour cette instance du handler.
        self.capture_session_id = str(uuid4())

        self._flow_sequence = 0
        self._lock = Lock()

    @staticmethod
    def _convert_value(value):
        """
        Convertit les valeurs en types compatibles JSON.
        """

        if value is None:
            return None

        if isinstance(value, bool):
            return value

        if isinstance(value, int):
            return value

        if isinstance(value, float):
            return value if math.isfinite(value) else None

        if isinstance(value, (list, tuple)):
            return [
                FlowHandler._convert_value(item)
                for item in value
            ]

        if isinstance(value, dict):
            return {
                str(key): FlowHandler._convert_value(item)
                for key, item in value.items()
            }

        if isinstance(value, str):
            return value

        return str(value)

    @classmethod
    def _extract_nfstream_data(cls, flow) -> dict:
        """
        Extrait les attributs disponibles dans l'objet NFlow.

        NFlow utilise __slots__ : on ne peut donc pas
        compter sur flow.__dict__.
        """

        attributes = getattr(type(flow), "__slots__", ())

        if isinstance(attributes, str):
            attributes = (attributes,)

        result = {}

        for attribute in attributes:
            if attribute.startswith("_") or attribute == "udps":
                continue

            try:
                value = getattr(flow, attribute)
            except AttributeError:
                continue

            result[attribute] = cls._convert_value(value)

        return result

    def process(self, flow) -> dict:
        """
        Transforme un NFlow et ajoute ses métadonnées.
        """

        with self._lock:
            self._flow_sequence += 1
            sequence = self._flow_sequence

        flow_data = self._extract_nfstream_data(flow)

        processed_flow = {
            "collector_id": self.collector_id,
            "capture_session_id": self.capture_session_id,
            "flow_sequence": sequence,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "flow": flow_data,
        }

        logger.info(
            "Flow traité : sequence=%s, src=%s, dst=%s",
            sequence,
            flow_data.get("src_ip"),
            flow_data.get("dst_ip"),
        )

        return processed_flow
