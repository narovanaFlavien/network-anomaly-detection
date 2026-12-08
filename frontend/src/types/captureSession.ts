
export interface CaptureSession {
  id: number;
  collector_id: number;
  mode: "MONITORING" | "TRAINING";
  interface_name: string;
  status: string;
  flows_received: number;
  started_at: string;
  ended_at: string | null;
}
