
import api from "../lib/api";
import type { Collector } from "../types/collector";

export async function getCollectors(): Promise<Collector[]> {
  const response = await api.get<Collector[]>("/collectors/");
  return response.data;
}
