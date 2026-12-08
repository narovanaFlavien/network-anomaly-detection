
export type ModelStatus = "READY" | "REJECTED" | string;

export interface ModelMetrics {
  accuracy?: number;
  precision_macro?: number;
  recall_macro?: number;
  f1_macro?: number;
  f1_weighted?: number;
  classification_report?: Record<string, unknown>;
  confusion_matrix?: unknown;
  [key: string]: unknown;
}

export interface MLModel {
  id: number;
  name: string;
  version: string;
  algorithm: string;
  status: ModelStatus;
  is_default: boolean;
  is_active: boolean;
  artifact_path: string;
  classes: string[];
  metrics: ModelMetrics | null;
  created_at: string;
  activated_at: string | null;
}

export interface ActivateModelResponse {
  message: string;
  model_id: number;
  name: string;
  version: string;
  is_active: boolean;
  activated_at: string;
}
