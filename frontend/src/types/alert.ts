
export type PredictedClass =
  | "NORMAL"
  | "SSH"
  | "PORT_SCAN"
  | "UNKNOWN";

export type AlertSeverity = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export type AlertStatus = "NEW" | "ACKNOWLEDGED" | "RESOLVED" | "IGNORED";

export interface Alert {
  id: number;
  predicted_class: PredictedClass;
  confidence: number | null;
  severity: string;
  message: string | null;
  session_id: number | null;
  model_id: number | null;
  src_ip: string | null;
  dst_ip: string | null;
  src_port: number | null;
  dst_port: number | null;
  protocol: string | null;
  status: string;
  flow_summary: Record<string, unknown> | null;
  detected_at: string;
}

export interface AlertFilters {
  skip: number;
  limit: number;
  status?: string;
  severity?: string;
  predicted_class?: string;
}

export interface UpdateAlertPayload {
  status?: string;
  severity?: string;
  message?: string | null;
}

export interface AlertListResponse {
  items: Alert[];
  total: number;
  skip: number;
  limit: number;
}