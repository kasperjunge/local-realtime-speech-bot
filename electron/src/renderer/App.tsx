import { useWebSocket } from "./hooks/useWebSocket";
import ChatView from "./components/ChatView";
import StatusBar from "./components/StatusBar";
import Settings from "./components/Settings";

export default function App() {
  const { state, messages, modelsLoaded, send } = useWebSocket();

  return (
    <div className="h-screen flex flex-col">
      {/* Draggable title bar area */}
      <div
        className="h-8 bg-slate-900 flex items-center justify-center text-xs text-slate-500"
        style={{ WebkitAppRegion: "drag" } as React.CSSProperties}
      >
        Danish Speech Bot
      </div>

      <Settings
        onConfig={(config) => send({ type: "config", ...config })}
      />

      <ChatView messages={messages} />

      <StatusBar
        state={state}
        modelsLoaded={modelsLoaded}
        onStart={() => send({ type: "start" })}
        onStop={() => send({ type: "stop" })}
      />
    </div>
  );
}
