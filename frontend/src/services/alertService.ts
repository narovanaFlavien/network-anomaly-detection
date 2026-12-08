
import api from "../lib/api";
import type {
  Alert,
  AlertFilters,
  UpdateAlertPayload,
  AlertListResponse
} from "../types/alert";

export async function getAlerts(
  filters: AlertFilters
): Promise<AlertListResponse> {
  const response = await api.get<AlertListResponse>("/alerts/", {
    params: filters,
  });

  return response.data;
}

export async function getAlertById(
  alertId: number
): Promise<Alert> {
  const response = await api.get<Alert>(`/alerts/${alertId}`);
  return response.data;
}

export async function updateAlert(
  alertId: number,
  payload: UpdateAlertPayload
): Promise<Alert> {
  const response = await api.patch<Alert>(
    `/alerts/${alertId}`,
    payload
  );

  return response.data;
}
