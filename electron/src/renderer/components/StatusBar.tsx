import type { BotState } from "../hooks/useWebSocket";

interface StatusBarProps {
  state: BotState;
  modelsLoaded: boolean;
  onStart: () => void;
  onStop: () => void;
}

const STATE_LABELS: Record<BotState, string> = {
  disconnected: "Afbrudt",
  connecting: "Forbinder...",
  idle: "Klar",
  listening: "Lytter...",
  processing: "Behandler...",
  speaking: "Taler...",
};

const STATE_COLORS: Record<BotState, string> = {
  disconnected: "bg-red-500",
  connecting: "bg-yellow-500",
  idle: "bg-slate-400",
  listening: "bg-green-500 animate-pulse",
  processing: "bg-blue-500 animate-pulse",
  speaking: "bg-purple-500 animate-pulse",
};

export default function StatusBar({
  state,
  modelsLoaded,
  onStart,
  onStop,
}: StatusBarProps) {
  const isActive = state === "listening" || state === "processing" || state === "speaking";

  return (
    <div className="flex items-center justify-between px-4 py-3 bg-slate-800 border-t border-slate-700">
      <div className="flex items-center gap-3">
        <div className={`w-3 h-3 rounded-full ${STATE_COLORS[state]}`} />
        <span className="text-sm text-slate-300">{STATE_LABELS[state]}</span>
      </div>

      {modelsLoaded && (
        <button
          onClick={isActive ? onStop : onStart}
          className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
            isActive
              ? "bg-red-600 hover:bg-red-700 text-white"
              : "bg-green-600 hover:bg-green-700 text-white"
          }`}
        >
          {isActive ? "Stop" : "Start"}
        </button>
      )}
    </div>
  );
}
