
import { useEffect, useState } from "react";
import type { Alert } from "../types/alert";

export type WebSocketStatus =
  | "connecting"
  | "connected"
  | "disconnected";

interface AlertWebSocketMessage {
  type: "alert.created";
  data: Alert;
}

interface UseAlertWebSocketReturn {
  status: WebSocketStatus;
  lastAlert: Alert | null;
}

function getWebSocketUrl(): string {
  const configuredUrl = import.meta.env.VITE_WS_URL as string | undefined;

  if (configuredUrl) {
    return configuredUrl;
  }

  const apiBaseUrl =
    (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1";

  const url = new URL(apiBaseUrl, window.location.origin);

  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = `${url.pathname.replace(/\/$/, "")}/ws/alerts`;

  return url.toString();
}

export function useAlertWebSocket(): UseAlertWebSocketReturn {
  const [status, setStatus] = useState<WebSocketStatus>("connecting");
  const [lastAlert, setLastAlert] = useState<Alert | null>(null);

  useEffect(() => {
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let reconnectAttempts = 0;
    let shouldReconnect = true;

    const connect = () => {
      if (!shouldReconnect) return;

      setStatus("connecting");

      try {
        socket = new WebSocket(getWebSocketUrl());

        socket.onopen = () => {
          reconnectAttempts = 0;
          setStatus("connected");
          console.info("[WebSocket] Connexion établie.");
        };

        socket.onmessage = (event: MessageEvent<string>) => {
          try {
            const message = JSON.parse(
              event.data
            ) as AlertWebSocketMessage;

            if (message.type === "alert.created" && message.data) {
              setLastAlert(message.data);
              console.info("[WebSocket] Nouvelle alerte reçue :", message.data);
            }
          } catch (error) {
            console.error(
              "[WebSocket] Impossible de lire le message reçu :",
              error
            );
          }
        };

        socket.onerror = (error) => {
          console.error("[WebSocket] Erreur de connexion :", error);
        };

        socket.onclose = () => {
          setStatus("disconnected");

          if (!shouldReconnect) return;

          reconnectAttempts += 1;

          // Délai progressif : 1 s, 2 s, 4 s, 8 s, puis maximum 10 s.
          const delay = Math.min(
            1000 * 2 ** (reconnectAttempts - 1),
            10000
          );

          console.warn(
            `[WebSocket] Connexion perdue. Nouvelle tentative dans ${delay / 1000}s.`
          );

          reconnectTimer = setTimeout(connect, delay);
        };
      } catch (error) {
        setStatus("disconnected");
        console.error("[WebSocket] Impossible de créer la connexion :", error);
      }
    };

    connect();

    return () => {
      shouldReconnect = false;

      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
      }

      if (socket) {
        // Retirer le gestionnaire pour éviter une reconnexion au démontage.
        socket.onclose = null;
        socket.close();
      }
    };
  }, []);

  return { status, lastAlert };
}
