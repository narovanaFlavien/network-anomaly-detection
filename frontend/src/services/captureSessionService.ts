
import api from "../lib/api";
import type { CaptureSession } from "../types/captureSession";

export async function getCollectorSessions(
  collectorId: number
): Promise<CaptureSession[]> {
  const response = await api.get<CaptureSession[]>(
    `/collectors/${collectorId}/sessions`
  );

  return response.data;
}
