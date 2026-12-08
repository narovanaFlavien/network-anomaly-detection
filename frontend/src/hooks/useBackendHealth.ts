
import { useEffect, useState } from "react";
import api from "../lib/api";

export type BackendStatus = "checking" | "online" | "offline";

interface HealthResponse {
  status: string;
  message: string;
}

export function useBackendHealth(intervalMs = 30_000): BackendStatus {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    let isMounted = true;

    const checkHealth = async () => {
      try {
        const response = await api.get<HealthResponse>("/health");

        if (isMounted) {
          setStatus(
            response.data.status === "ok" ? "online" : "offline"
          );
        }
      } catch {
        if (isMounted) {
          setStatus("offline");
        }
      }
    };

    void checkHealth();

    const intervalId = window.setInterval(() => {
      void checkHealth();
    }, intervalMs);

    return () => {
      isMounted = false;
      window.clearInterval(intervalId);
    };
  }, [intervalMs]);

  return status;
}
