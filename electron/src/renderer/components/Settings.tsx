import { useState } from "react";

interface SettingsProps {
  onConfig: (config: Record<string, string>) => void;
}

const SPEAKERS = [
  { value: "ida", label: "Ida" },
  { value: "tor", label: "Tor" },
  { value: "liv", label: "Liv" },
  { value: "ask", label: "Ask" },
  { value: "kaj", label: "Kaj" },
];

export default function Settings({ onConfig }: SettingsProps) {
  const [model, setModel] = useState("gemma3:270m");
  const [speaker, setSpeaker] = useState("ida");
  const [expanded, setExpanded] = useState(false);

  const handleModelChange = (value: string) => {
    setModel(value);
    onConfig({ model: value });
  };

  const handleSpeakerChange = (value: string) => {
    setSpeaker(value);
    onConfig({ speaker: value });
  };

  return (
    <div className="bg-slate-800 border-b border-slate-700">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-2 flex items-center justify-between text-sm text-slate-400 hover:text-slate-300 transition-colors"
      >
        <span>Indstillinger</span>
        <span className={`transition-transform ${expanded ? "rotate-180" : ""}`}>
          ▼
        </span>
      </button>

      {expanded && (
        <div className="px-4 pb-3 space-y-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">
              Ollama Model
            </label>
            <input
              type="text"
              value={model}
              onChange={(e) => handleModelChange(e.target.value)}
              className="w-full px-2 py-1.5 text-sm bg-slate-900 border border-slate-600 rounded-lg text-slate-200 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">
              Stemme
            </label>
            <div className="flex gap-2">
              {SPEAKERS.map((s) => (
                <button
                  key={s.value}
                  onClick={() => handleSpeakerChange(s.value)}
                  className={`px-3 py-1 text-sm rounded-lg transition-colors ${
                    speaker === s.value
                      ? "bg-blue-600 text-white"
                      : "bg-slate-700 text-slate-300 hover:bg-slate-600"
                  }`}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
