
import logging
import math

from datetime import datetime, timezone
from threading import Lock


logger = logging.getLogger(__name__)


class FlowDataValidationError(Exception):
    """Les données extraites ne respectent pas le schéma du backend."""


class FlowHandler:
    """
    Transforme les objets NFlow de NFStream en dictionnaires
    compatibles avec le schéma FlowData du backend.
    """

    # Champs obligatoires définis dans backend/schemas/flow.py.
    REQUIRED_FIELDS = (
        "src_ip",
        "dst_ip",
        "src_port",
        "dst_port",
        "protocol",
        "ip_version",

        "bidirectional_duration_ms",
        "src2dst_duration_ms",
        "dst2src_duration_ms",

        "bidirectional_packets",
        "src2dst_packets",
        "dst2src_packets",

        "bidirectional_bytes",
        "src2dst_bytes",
        "dst2src_bytes",

        "bidirectional_min_ps",
        "bidirectional_mean_ps",
        "bidirectional_stddev_ps",
        "bidirectional_max_ps",

        "src2dst_min_ps",
        "src2dst_mean_ps",
        "src2dst_stddev_ps",
        "src2dst_max_ps",

        "dst2src_min_ps",
        "dst2src_mean_ps",
        "dst2src_stddev_ps",
        "dst2src_max_ps",

        "bidirectional_min_piat_ms",
        "bidirectional_mean_piat_ms",
        "bidirectional_stddev_piat_ms",
        "bidirectional_max_piat_ms",

        "src2dst_min_piat_ms",
        "src2dst_mean_piat_ms",
        "src2dst_stddev_piat_ms",
        "src2dst_max_piat_ms",

        "dst2src_min_piat_ms",
        "dst2src_mean_piat_ms",
        "dst2src_stddev_piat_ms",
        "dst2src_max_piat_ms",

        "src2dst_syn_packets",
        "src2dst_ack_packets",
        "src2dst_rst_packets",
        "src2dst_fin_packets",
        "src2dst_psh_packets",

        "dst2src_syn_packets",
        "dst2src_ack_packets",
        "dst2src_rst_packets",
        "dst2src_fin_packets",
        "dst2src_psh_packets",
    )

    def __init__(self):
        self._flow_sequence = 0
        self._lock = Lock()

    # --------------------------------------------------
    # GESTION DE LA SÉQUENCE
    # --------------------------------------------------

    def reset_sequence(self):
        """
        Réinitialise le compteur au début d'une nouvelle session.
        """

        with self._lock:
            self._flow_sequence = 0

        logger.info("Compteur de séquence des flows réinitialisé.")

    # --------------------------------------------------
    # CONVERSION DES VALEURS
    # --------------------------------------------------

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

    # --------------------------------------------------
    # EXTRACTION DES DONNÉES NFSTREAM
    # --------------------------------------------------

    @classmethod
    def _extract_nfstream_data(cls, flow) -> dict:
        """
        Extrait les attributs publics de NFlow.

        NFStream utilise __slots__. On parcourt également
        les classes parentes pour ne pas perdre d'attributs.
        """

        result = {}

        for flow_class in reversed(type(flow).__mro__):

            attributes = getattr(flow_class, "__slots__", ())

            if isinstance(attributes, str):
                attributes = (attributes,)

            for attribute in attributes:

                if not isinstance(attribute, str):
                    continue

                if attribute.startswith("_") or attribute == "udps":
                    continue

                try:
                    value = getattr(flow, attribute)
                except AttributeError:
                    continue

                result[attribute] = cls._convert_value(value)

        # Vérification directe des champs requis.
        # Cela permet aussi de récupérer les propriétés
        # qui ne sont pas déclarées dans __slots__.
        for field in cls.REQUIRED_FIELDS:

            try:
                value = getattr(flow, field)
            except AttributeError:
                continue

            result[field] = cls._convert_value(value)

        return result

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    @classmethod
    def _validate_flow_data(cls, flow_data: dict):
        """
        Vérifie que tous les champs exigés par le backend
        sont présents et ne sont pas None.
        """

        missing_fields = [
            field
            for field in cls.REQUIRED_FIELDS
            if field not in flow_data or flow_data[field] is None
        ]

        if missing_fields:
            raise FlowDataValidationError(
                "Champs NFStream manquants ou invalides : "
                + ", ".join(missing_fields)
            )

    # --------------------------------------------------
    # TRAITEMENT PRINCIPAL
    # --------------------------------------------------

    def process(self, flow) -> dict:
        """
        Transforme un objet NFlow en données plates.

        Les identifiants collector_id et capture_session_id
        ne sont pas ajoutés ici. Ils seront ajoutés au niveau
        du lot par le Publisher.
        """

        flow_data = self._extract_nfstream_data(flow)

        self._validate_flow_data(flow_data)

        with self._lock:
            self._flow_sequence += 1
            sequence = self._flow_sequence

        processed_flow = {
            "flow_sequence": sequence,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            **flow_data,
        }

        logger.info(
            "Flow traité : sequence=%s, src=%s:%s, dst=%s:%s",
            sequence,
            processed_flow.get("src_ip"),
            processed_flow.get("src_port"),
            processed_flow.get("dst_ip"),
            processed_flow.get("dst_port"),
        )

        return processed_flow
