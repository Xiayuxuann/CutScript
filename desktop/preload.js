const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("cutscriptDesktop", {
  isDesktop: true,
  platform: process.platform,
  version: "1.0.0",
});
