
import api from "../lib/api";

import type {
  TrainingRun,
  PrepareDatasetResult,
  TrainResult,
  EvaluationResult,
  RegisterModelResult,
} from "../types/training";

export async function getTrainingRuns(): Promise<TrainingRun[]> {
  const response = await api.get<TrainingRun[]>("/training/");
  return response.data;
}

export async function getTrainingRun(
  runId: number,
): Promise<TrainingRun> {
  const response = await api.get<TrainingRun>(`/training/${runId}`);
  return response.data;
}

export async function prepareDataset(
  runId: number,
): Promise<PrepareDatasetResult> {
  const response = await api.post<PrepareDatasetResult>(
    `/training/${runId}/prepare`,
  );
  return response.data;
}

export async function trainModel(
  runId: number,
): Promise<TrainResult> {
  const response = await api.post<TrainResult>(
    `/training/${runId}/train`,
  );
  return response.data;
}

export async function evaluateModel(
  runId: number,
): Promise<EvaluationResult> {
  const response = await api.post<EvaluationResult>(
    `/training/${runId}/evaluate`,
  );
  return response.data;
}

export async function registerTrainingModel(
  runId: number,
): Promise<RegisterModelResult> {
  const response = await api.post<RegisterModelResult>(
    `/models/from-training/${runId}`,
  );
  return response.data;
}
