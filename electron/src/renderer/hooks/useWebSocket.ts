import { useCallback, useEffect, useRef, useState } from "react";

export interface Message {
  role: "user" | "assistant";
  text: string;
  streaming?: boolean;
}

export type BotState = "disconnected" | "connecting" | "idle" | "listening" | "processing" | "speaking";

interface UseWebSocketReturn {
  state: BotState;
  messages: Message[];
  modelsLoaded: boolean;
  send: (data: Record<string, unknown>) => void;
}

declare global {
  interface Window {
    api?: { backendUrl: string };
  }
}

const WS_URL = window.api?.backendUrl ?? "ws://localhost:8765/ws";
const RECONNECT_DELAY = 2000;

export function useWebSocket(): UseWebSocketReturn {
  const [state, setState] = useState<BotState>("disconnected");
  const [messages, setMessages] = useState<Message[]>([]);
  const [modelsLoaded, setModelsLoaded] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>();
  const streamingText = useRef("");

  const connect = useCallback(() => {
    // Close any existing connection first
    if (wsRef.current) {
      wsRef.current.onclose = null; // Prevent stale onclose from interfering
      wsRef.current.close();
      wsRef.current = null;
    }
    clearTimeout(reconnectTimer.current);

    setState("connecting");
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      if (wsRef.current !== ws) return; // Stale
      setState("idle");
    };

    ws.onclose = () => {
      if (wsRef.current !== ws) return; // Stale — another WS already replaced us
      wsRef.current = null;
      setState("disconnected");
      setModelsLoaded(false);
      reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY);
    };

    ws.onerror = () => {
      ws.close();
    };

    ws.onmessage = (event) => {
      if (wsRef.current !== ws) return; // Stale

      let data: Record<string, unknown>;
      try {
        data = JSON.parse(event.data);
      } catch {
        return;
      }

      switch (data.type) {
        case "state":
          setState(data.state as BotState);
          break;

        case "models_loaded":
          setModelsLoaded(true);
          break;

        case "transcription":
          setMessages((prev) => [
            ...prev,
            { role: "user", text: data.text as string },
          ]);
          streamingText.current = "";
          break;

        case "response_chunk": {
          const chunk = data.text as string;
          streamingText.current +=
            (streamingText.current ? " " : "") + chunk;
          const currentText = streamingText.current;
          setMessages((prev) => {
            const last = prev[prev.length - 1];
            if (last?.role === "assistant" && last.streaming) {
              return [
                ...prev.slice(0, -1),
                { role: "assistant", text: currentText, streaming: true },
              ];
            }
            return [
              ...prev,
              { role: "assistant", text: currentText, streaming: true },
            ];
          });
          break;
        }

        case "response_done": {
          const fullText = data.full_text as string;
          streamingText.current = "";
          setMessages((prev) => {
            const last = prev[prev.length - 1];
            if (last?.role === "assistant" && last.streaming) {
              return [
                ...prev.slice(0, -1),
                { role: "assistant", text: fullText },
              ];
            }
            return [...prev, { role: "assistant", text: fullText }];
          });
          break;
        }

        case "error":
          console.error("Backend error:", data.message);
          break;
      }
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimer.current);
      if (wsRef.current) {
        wsRef.current.onclose = null; // Prevent reconnect on cleanup
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  const send = useCallback((data: Record<string, unknown>) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(data));
    }
  }, []);

  return { state, messages, modelsLoaded, send };
}
