# CutScript Desktop App (Electron)

Package CutScript as a native desktop application (`.exe` on Windows, `.dmg` on macOS, `.AppImage` on Linux) that automatically spawns the local Python backend and opens the studio in a dedicated dark window.

## Prerequisites
- Built frontend bundle (`cd ../frontend && npm run build`)
- Python 3.10+ environment with `backend/requirements.txt` installed (auto-detected from `.venv`, `CONDA_PREFIX`, `CUTSCRIPT_PYTHON`, or `PATH`)

## Run Desktop Shell in Dev Mode
```bash
cd desktop
npm install
npm start
```

## Build Installers
```bash
# Windows NSIS installer (.exe)
npm run build:win

# macOS (.dmg)
npm run build:mac

# Linux (.AppImage)
npm run build:linux
```

Built installers are output to `desktop/dist/`.
