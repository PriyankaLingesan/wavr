import { useCallback, useEffect, useRef, useState } from "react";
import { buildWsUrl } from "../api/client.js";

// useWebSocket — connects to the backend /ws endpoint, exposes the latest
// state snapshot, a connection flag, and a sender for control commands.
// Automatically reconnects with a capped backoff.
export function useWebSocket() {
  const [connected, setConnected] = useState(false);
  const [state, setState] = useState(null);
  const wsRef = useRef(null);
  const retryRef = useRef(0);
  const closedByUser = useRef(false);

  const connect = useCallback(() => {
    closedByUser.current = false;
    const ws = new WebSocket(buildWsUrl());
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      retryRef.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        setState(JSON.parse(event.data));
      } catch {
        /* ignore malformed payloads */
      }
    };

    ws.onclose = () => {
      setConnected(false);
      if (closedByUser.current) return;
      // Exponential backoff capped at 5s.
      const delay = Math.min(5000, 500 * 2 ** retryRef.current);
      retryRef.current += 1;
      setTimeout(connect, delay);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      closedByUser.current = true;
      wsRef.current?.close();
    };
  }, [connect]);

  const send = useCallback((payload) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(payload));
    }
  }, []);

  return { connected, state, send };
}
