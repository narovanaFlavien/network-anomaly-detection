
export type TrainingStatus =
  | "COLLECTING"
  | "READY"
  | "TRAINING"
  | "EVALUATING"
  | "COMPLETED"
  | "REJECTED"
  | "FAILED";

export interface TrainingRun {
  id: number;
  capture_session_id: number;
  status: TrainingStatus;
  total_flows: number;
  normal_flows: number;
  dataset_path: string | null;
  metrics: Record<string, any> | null;
  model_id: number | null;
  started_at: string;
  completed_at: string | null;
  error_message: string | null;
}

export interface PrepareDatasetResult {
  run_id: number;
  output_dir: string;
  total_flows: number;
  duplicates_removed: number;
  class_distribution: Record<string, number>;
  train_samples: number;
  test_samples: number;
}

export interface TrainResult {
  message: string;
  run_id: number;
  training_samples: number;
  test_samples: number;
  transformed_features: number;
  training_time_seconds: number;
  classes: string[];
  artifact_dir: string;
}

export interface EvaluationResult {
  message: string;
  accepted: boolean;
  training_status: "COMPLETED" | "REJECTED";
  run_id: number;
  test_samples: number;
  accuracy: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  f1_weighted: number;
  classification_report: Record<string, any>;
  confusion_matrix: {
    labels: string[];
    values: number[][];
  };
  artifact_dir: string;
}

export interface RegisterModelResult {
  message: string;
  model_id: number;
  name: string;
  version: string;
  status: string;
  is_default: boolean;
  is_active: boolean;
}
