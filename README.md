<div align="center">

# ✂️ CutScript

**Edit video like a document — 100% local, open-source AI rough-cut studio.**

Auto-remove silences, filler words, and aborted bad takes (NG retakes), preview cuts in real time with zero rendering wait, and export to **MP4**, **remapped SRT**, **DaVinci Resolve / Final Cut Pro (FCPXML)**, **Premiere Pro (EDL)**, or **Jianying / CapCut Draft**.

[![License: MIT](https://img.shields.io/badge/License-MIT-violet.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![React 19 + TypeScript](https://img.shields.io/badge/Frontend-React%2019%20%2B%20TS-61dafb.svg)](https://react.dev/)
[![Local First](https://img.shields.io/badge/Privacy-100%25%20Local--First-10b981.svg)](#)

[**English**](#why-cutscript) · [**中文简介**](#-中文简介) · [**Quick Start**](#-quick-start) · [**Roadmap**](#-roadmap)

<br />

<img src="docs/assets/cutscript-studio-preview.png" alt="CutScript Studio Editor Preview" width="100%" />

</div>

---

## Why CutScript?

Talking-head videos, screen-recorded tutorials, and podcasts spend **80% of editing time on tedious rough cuts**: deleting awkward pauses, "um / uh / 嗯 / 啊" filler words, and repeated failed takes where you stumbled and started the sentence over.

Commercial tools charge **$15–$30/month**, cap monthly hours, and upload your raw footage to the cloud. Existing open-source scripts are CLI-only and only detect silence volume — they have no idea when you repeated a sentence three times.

| Feature | **CutScript (Open Source)** | Descript / Gling / TimeBolt | `auto-editor` (CLI) |
| :--- | :---: | :---: | :---: |
| **Price** | **Free forever (MIT)** | $15–$30 / month | Free |
| **100% Local & Private** | ✅ Local Whisper + FFmpeg | ❌ Cloud upload | ✅ |
| **Document-Style Visual UI** | ✅ Click/strike words to cut | ✅ | ❌ CLI only |
| **Silence Removal + Breath Padding** | ✅ Adjustable + Snap padding | ✅ | ✅ |
| **Filler Word Cleanup (EN + ZH)** | ✅ Built-in + Custom list | ✅ (weak on ZH) | ❌ |
| **Bad-Take / NG Retake Detection** | ✅ Offline heuristic + Optional LLM | ✅ Paid only | ❌ |
| **Zero-Render Skip-Cut Preview** | ✅ Virtual EDL playback | ✅ | ❌ |
| **Lossless NLE Timeline Export** | ✅ **FCPXML / EDL / CapCut JSON** | Paid tiers | Partial |
| **Remapped SRT Subtitles** | ✅ Auto-shifted to cut timeline | ✅ | ❌ |

---

## ✨ Key Features

- **🎙️ Local Word-Level Transcription**: Powered by [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) with Silero VAD and automatic CUDA GPU acceleration (falls back cleanly to CPU).
- **🧠 3-in-1 Smart Rough-Cut Engine**:
  1. **Long Silence Removal** with configurable minimum gap and breath-preserving **padding** (`0–350ms`).
  2. **Filler Word Detection** for both Chinese (`嗯、啊、呃、就是说...`) and English (`um, uh, like, you know...`) plus custom phrases.
  3. **NG / Bad-Take Detection** — automatically detects stumbled/restarted takes offline via prefix & similarity analysis, with optional **Ollama / DeepSeek / OpenAI-compatible LLM** semantic refinement.
- **📝 Edit Video Like a Document**: Color-coded interactive transcript (`Silence`, `Filler`, `NG Retake`). Click any word to seek, double-click or right-click to cut/restore, or toggle whole sentences with full `Ctrl+Z` / `Ctrl+Y` Undo/Redo.
- **⚡ Real-Time Skip-Cut Preview**: Instant virtual-EDL playback skips deleted sections smoothly without waiting for video re-encoding, complete with live subtitle overlay and interactive Canvas audio waveform.
- **🎬 Multi-Format Studio Export**:
  - **MP4** via FFmpeg with anti-click audio crossfades (`afade`) at every cut point
  - **Remapped SRT** subtitles aligned precisely to the shortened timeline
  - **FCPXML 1.10** for **DaVinci Resolve** & **Final Cut Pro** (lossless editing!)
  - **CMX 3600 EDL** for **Adobe Premiere Pro** & universal NLEs
  - **Jianying / CapCut Draft JSON** timeline blueprint
- **🎁 Built-in 3-Second Demo**: Try the complete editing & export workflow immediately without uploading a file.

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+** (CUDA GPU optional; runs on CPU too)
- **Node.js 18+**
- **FFmpeg** (automatically bundled via `imageio-ffmpeg` if not installed on system `PATH`)

### 1. Clone the repository
```bash
git clone https://github.com/Xiayuxuann/CutScript.git
cd CutScript
```

### 2. Install Backend & Frontend Dependencies
```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### 3. Run CutScript

**Option A — One-click launcher (Windows PowerShell):**
```powershell
.\start.ps1
```

**Option B — Manual start (Windows / macOS / Linux):**
```bash
# Terminal 1: Start FastAPI backend (port 8000)
cd backend
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start React frontend (port 5173)
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser — click **"体验内置口播 Demo"** to test immediately, or drop in your own MP4/MOV/MKV recording!

---

## 🏗️ Architecture

```text
CutScript/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI routes & media streaming
│   │   ├── config.py                # Paths, filler presets & FFmpeg resolver
│   │   ├── models.py                # Pydantic timeline & project schemas
│   │   └── services/
│   │       ├── media.py             # FFmpeg probing, waveform peaks, anti-click MP4 render
│   │       ├── transcriber.py       # faster-whisper local ASR with word timestamps
│   │       ├── analyzer.py          # Silence, filler & NG retake detection engine
│   │       ├── exporter.py          # MP4, remapped SRT, FCPXML 1.10, EDL, Jianying JSON
│   │       └── project_store.py     # Local JSON persistence & built-in demo generator
│   └── tests/
│       └── test_pipeline.py         # Automated end-to-end tests
└── frontend/
    └── src/
        ├── App.tsx                  # Studio workspace & Undo/Redo state
        └── components/
            ├── UploadLanding.tsx    # Drag & drop uploader + Demo launcher
            ├── SmartCutSidebar.tsx  # Threshold sliders, fillers & optional LLM config
            ├── TranscriptEditor.tsx # Document-style word/sentence cut editor
            ├── VideoPlayer.tsx      # Real-time virtual-EDL skip-cut preview
            ├── WaveformTimeline.tsx # Interactive Canvas waveform scrubber
            └── ExportModal.tsx      # Multi-format export dialog
```

---

## 🗺️ Roadmap

- [x] Local `faster-whisper` word-level transcription (CUDA / CPU)
- [x] Silence + breath padding, EN/ZH filler cleanup, offline & LLM NG-retake detection
- [x] Document-style interactive editor + zero-render skip-cut preview + Canvas waveform
- [x] Export to MP4 (anti-click audio fade), remapped SRT, FCPXML 1.10, CMX 3600 EDL, Jianying JSON
- [ ] Screen-recording static-frame auto-speedup (4x–8x fast-forward during silent builds/waits)
- [ ] Local studio voice denoising & loudness normalization (`-14 LUFS`)
- [ ] FunASR / Paraformer native backend option for ultra-fast Chinese ASR
- [ ] One-click desktop installer (Tauri / Electron) & Docker Compose image

---

## 🇨🇳 中文简介

**CutScript** 是一款 **100% 本地运行、免费开源的 AI 口播与录屏粗剪神器**，旨在成为 Descript / Gling / TimeBolt 的免费离线平替：

- **三合一自动清废片**：一键识别并划掉长静音、中英文口癖词（嗯/啊/呃/就是说等），以及口播时最耗时间的**说错重录 NG 片段**（支持纯离线启发式识别，也支持接入本地 Ollama / DeepSeek / OpenAI 深度语义判别）。
- **像改 Word 一样剪视频**：单击文字跳转播放、双击/右键切除或恢复、支持整句切除与 `Ctrl+Z` 撤销，**无需渲染即可实时跳过废片预览节奏**。
- **无缝对接专业剪辑软件**：除了直接导出带防爆音淡化的 MP4 和自动重新对齐的 SRT 字幕外，更支持无损导出 **DaVinci Resolve / Final Cut Pro (FCPXML)**、**Premiere Pro (EDL)** 与 **剪映草稿工程**。

---

## 🤝 Contributing & License

Contributions, issues, and feature requests are welcome!
Licensed under the [MIT License](LICENSE).
