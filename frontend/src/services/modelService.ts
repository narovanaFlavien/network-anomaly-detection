
import api from "../lib/api";
import type {
  MLModel,
  ActivateModelResponse,
} from "../types/model";

export async function getModels(): Promise<MLModel[]> {
  const response = await api.get<MLModel[]>("/models/");
  return response.data;
}

export async function activateModel(
  modelId: number,
): Promise<ActivateModelResponse> {
  const response = await api.post<ActivateModelResponse>(
    `/models/${modelId}/activate`,
  );

  return response.data;
}
