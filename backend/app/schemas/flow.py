
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress


class FlowData(BaseModel):
    """
    Représente un flow NFStream reçu par le backend.

    Les champs numériques ci-dessous correspondent aux données
    brutes nécessaires au modèle Extra Trees.
    """

    model_config = ConfigDict(extra="allow")

    # Métadonnées de traçabilité
    flow_sequence: int = Field(ge=1)
    captured_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # Informations réseau
    src_ip: IPvAnyAddress
    dst_ip: IPvAnyAddress
    src_port: int = Field(ge=0, le=65535)
    dst_port: int = Field(ge=0, le=65535)
    protocol: int
    ip_version: int

    # Durées
    bidirectional_duration_ms: float
    src2dst_duration_ms: float
    dst2src_duration_ms: float

    # Nombre de paquets
    bidirectional_packets: float
    src2dst_packets: float
    dst2src_packets: float

    # Nombre d'octets
    bidirectional_bytes: float
    src2dst_bytes: float
    dst2src_bytes: float

    # Tailles des paquets
    bidirectional_min_ps: float
    bidirectional_mean_ps: float
    bidirectional_stddev_ps: float
    bidirectional_max_ps: float

    src2dst_min_ps: float
    src2dst_mean_ps: float
    src2dst_stddev_ps: float
    src2dst_max_ps: float

    dst2src_min_ps: float
    dst2src_mean_ps: float
    dst2src_stddev_ps: float
    dst2src_max_ps: float

    # Intervalles entre les paquets (PIAT)
    bidirectional_min_piat_ms: float
    bidirectional_mean_piat_ms: float
    bidirectional_stddev_piat_ms: float
    bidirectional_max_piat_ms: float

    src2dst_min_piat_ms: float
    src2dst_mean_piat_ms: float
    src2dst_stddev_piat_ms: float
    src2dst_max_piat_ms: float

    dst2src_min_piat_ms: float
    dst2src_mean_piat_ms: float
    dst2src_stddev_piat_ms: float
    dst2src_max_piat_ms: float

    # Flags TCP sélectionnés par le modèle
    src2dst_syn_packets: float
    src2dst_ack_packets: float
    src2dst_rst_packets: float
    src2dst_fin_packets: float
    src2dst_psh_packets: float

    dst2src_syn_packets: float
    dst2src_ack_packets: float
    dst2src_rst_packets: float
    dst2src_fin_packets: float
    dst2src_psh_packets: float


class FlowBatchRequest(BaseModel):
    """Lot de flows transmis par le collector."""

    collector_id: int = Field(gt=0)
    capture_session_id: int = Field(gt=0)

    flows: list[FlowData] = Field(min_length=1)


class FlowBatchResponse(BaseModel):
    """Confirmation de réception d'un lot."""

    received: int
    processed: int
    rejected: int = 0
    message: str
