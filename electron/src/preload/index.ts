import { contextBridge } from "electron";

contextBridge.exposeInMainWorld("api", {
  backendUrl: "ws://localhost:8765/ws",
});
