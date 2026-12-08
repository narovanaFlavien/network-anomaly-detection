
export type CollectorStatus =
  | "STOPPED"
  | "IDLE"
  | "MONITORING"
  | "TRAINING"
  | "ERROR";

export interface Collector {
  id: number;
  name: string;
  hostname: string | null;
  status: CollectorStatus;
  current_interface: string | null;
  last_seen_at: string | null;
  created_at: string;
}
