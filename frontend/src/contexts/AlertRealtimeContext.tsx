
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";
import type { ReactNode } from "react";

import { useAlertWebSocket } from "../hooks/useAlertWebSocket";
import type { WebSocketStatus } from "../hooks/useAlertWebSocket";
import type { Alert } from "../types/alert";

export interface AlertNotification {
  id: number;
  alert: Alert;
  receivedAt: string;
  read: boolean;
}

interface AlertRealtimeContextType {
  status: WebSocketStatus;
  lastAlert: Alert | null;
  notifications: AlertNotification[];
  unreadCount: number;
  connectionVersion: number;
  activeToast: AlertNotification | null;
  markNotificationRead: (id: number) => void;
  markAllNotificationsRead: () => void;
  dismissToast: () => void;
}

const AlertRealtimeContext =
  createContext<AlertRealtimeContextType | null>(null);

interface ProviderProps {
  children: ReactNode;
}

export function AlertRealtimeProvider({ children }: ProviderProps) {
  const { status, lastAlert } = useAlertWebSocket();

  const [notifications, setNotifications] = useState<AlertNotification[]>([]);
  const [activeToast, setActiveToast] =
    useState<AlertNotification | null>(null);

  const [connectionVersion, setConnectionVersion] = useState(0);

  // Détecter chaque nouvelle connexion WebSocket.
  useEffect(() => {
    if (status === "connected") {
      setConnectionVersion((version) => version + 1);
    }
  }, [status]);

  // Transformer chaque nouvelle alerte en notification.
  useEffect(() => {
    if (!lastAlert) return;

    const notification: AlertNotification = {
      id: lastAlert.id,
      alert: lastAlert,
      receivedAt: new Date().toISOString(),
      read: false,
    };

    setNotifications((previous) => {
      // Éviter les doublons.
      if (previous.some((item) => item.id === lastAlert.id)) {
        return previous;
      }

      return [notification, ...previous].slice(0, 30);
    });

    setActiveToast(notification);
  }, [lastAlert]);

  // Faire disparaître automatiquement le toast après 6 secondes.
  useEffect(() => {
    if (!activeToast) return;

    const timer = setTimeout(() => {
      setActiveToast(null);
    }, 6000);

    return () => clearTimeout(timer);
  }, [activeToast]);

  const markNotificationRead = (id: number) => {
    setNotifications((previous) =>
      previous.map((notification) =>
        notification.id === id
          ? { ...notification, read: true }
          : notification
      )
    );
  };

  const markAllNotificationsRead = () => {
    setNotifications((previous) =>
      previous.map((notification) => ({
        ...notification,
        read: true,
      }))
    );
  };

  const unreadCount = notifications.filter(
    (notification) => !notification.read
  ).length;

  return (
    <AlertRealtimeContext.Provider
      value={{
        status,
        lastAlert,
        notifications,
        unreadCount,
        connectionVersion,
        activeToast,
        markNotificationRead,
        markAllNotificationsRead,
        dismissToast: () => setActiveToast(null),
      }}
    >
      {children}
    </AlertRealtimeContext.Provider>
  );
}

export function useAlertRealtime() {
  const context = useContext(AlertRealtimeContext);

  if (!context) {
    throw new Error(
      "useAlertRealtime doit être utilisé dans AlertRealtimeProvider."
    );
  }

  return context;
}
