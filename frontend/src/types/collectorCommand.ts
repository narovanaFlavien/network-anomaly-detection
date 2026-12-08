
export type CollectorCommandType =
  | "START_MONITORING"
  | "STOP_MONITORING"
  | "START_TRAINING"
  | "STOP_TRAINING"
  | "GET_STATUS";

export type CollectorCommandStatus =
  | "PENDING"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED";

export interface CollectorCommand {
  id: number;
  collector_id: number;
  command: CollectorCommandType;
  payload: Record<string, unknown> | null;
  status: CollectorCommandStatus;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  claimed_at: string | null;
  executed_at: string | null;
}
