
import api from "../lib/api";
import type {
  CollectorCommand,
  CollectorCommandType,
} from "../types/collectorCommand";

interface CreateCommandPayload {
  command: CollectorCommandType;
  payload?: Record<string, unknown> | null;
}

export async function createCollectorCommand(
  collectorId: number,
  data: CreateCommandPayload
): Promise<CollectorCommand> {
  const response = await api.post<CollectorCommand>(
    `/collectors/${collectorId}/commands`,
    data
  );

  return response.data;
}

export async function getCollectorCommands(
  collectorId: number
): Promise<CollectorCommand[]> {
  const response = await api.get<CollectorCommand[]>(
    `/collectors/${collectorId}/commands`
  );

  return response.data;
}
