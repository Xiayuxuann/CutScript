<div align="center">

# ✂️ CutScript

**Edit video like a document — 100% local, open-source AI rough-cut studio.**

Auto-remove silences, filler words, and aborted bad takes (NG retakes), preview cuts in real time with zero rendering wait, and export to **MP4**, **remapped SRT**, **DaVinci Resolve / Final Cut Pro (FCPXML)**, **Premiere Pro (EDL)**, or **Jianying / CapCut Draft**.

[![Release](https://img.shields.io/badge/Release-v1.0.0-E85D2A.svg)](CHANGELOG.md)
[![CI](https://github.com/Xiayuxuann/CutScript/actions/workflows/ci.yml/badge.svg)](https://github.com/Xiayuxuann/CutScript/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3f3f46.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3b82f6.svg)](https://www.python.org/)
[![React 19 + TypeScript](https://img.shields.io/badge/Frontend-React%2019%20%2B%20TS-06b6d4.svg)](https://react.dev/)
[![Local First](https://img.shields.io/badge/Privacy-100%25%20Local--First-10b981.svg)](#)

[**English**](README.md) · [**简体中文**](README_zh.md) · [**Quick Start**](#-quick-start) · [**Visual Tour**](#-visual-tour) · [**Changelog**](CHANGELOG.md) · [**Contributing**](CONTRIBUTING.md)

<br />

<img src="docs/assets/cutscript-studio-preview.png" alt="CutScript Pro-NLE Studio Editor Preview" width="100%" />

</div>

---

## Why CutScript?

Talking-head videos, screen-recorded tutorials, and podcasts spend **80% of editing time on tedious rough cuts**: deleting awkward pauses, "um / uh / 嗯 / 啊" filler words, and repeated failed takes where you stumbled and started the sentence over.

Commercial tools charge **$15–$30/month**, cap monthly hours, and upload your raw footage to the cloud. Existing open-source scripts are CLI-only and only detect silence volume — they have no idea when you repeated a sentence three times.

| Feature | **CutScript (Open Source)** | Descript / Gling / TimeBolt | `auto-editor` (CLI) |
| :--- | :---: | :---: | :---: |
| **Price** | **Free forever (MIT)** | $15–$30 / month | Free |
| **100% Local & Private** | ✅ Local Whisper + FFmpeg | ❌ Cloud upload | ✅ |
| **Pro-NLE Document UI** | ✅ Editorial script + NLE timeline | ✅ | ❌ CLI only |
| **Silence Removal + Breath Padding** | ✅ Adjustable + Snap padding | ✅ | ✅ |
| **Filler Word Cleanup (EN + ZH)** | ✅ Built-in + Custom list | ✅ (weak on ZH) | ❌ |
| **Bad-Take / NG Retake Detection** | ✅ Offline heuristic + Optional LLM | ✅ Paid only | ❌ |
| **Zero-Render Skip-Cut Preview** | ✅ Virtual EDL playback | ✅ | ❌ |
| **Lossless NLE Timeline Export** | ✅ **FCPXML / EDL / CapCut JSON** | Paid tiers | Partial |
| **Remapped SRT Subtitles** | ✅ Auto-shifted to cut timeline | ✅ | ❌ |

---

## 📸 Visual Tour

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/cutscript-podcast-preview.png" alt="CutScript 2-Speaker Podcast Diarization Studio" width="100%" />
      <p align="center"><sub><b>Multi-Speaker Podcast Diarization</b> — Offline MFCC speaker tracks, talk-time bars & one-click mute</sub></p>
    </td>
    <td width="50%">
      <img src="docs/assets/cutscript-export-modal.png" alt="CutScript Multi-Format Export Modal" width="100%" />
      <p align="center"><sub><b>Multi-Format Export & Audio Mastering</b> — MP4 with Studio Denoise & -14 LUFS, FCPXML, EDL, CapCut & SRT</sub></p>
    </td>
  </tr>
  <tr>
    <td colspan="2">
      <img src="docs/assets/cutscript-launcher.png" alt="CutScript Project Launcher" width="100%" />
      <p align="center"><sub><b>Project Launcher</b> — Whisper / FunASR Paraformer selector, CUDA detection, Solo & 2-Speaker Podcast demos</sub></p>
    </td>
  </tr>
</table>

---

## 🎙️ Built-in Real AI-Voiced Demo

CutScript ships with a compact, zero-copyright **neural-voiced talking-head demo** (`backend/assets/demo_talking_head.mp4`, synthesized via open-source `edge-tts` `zh-CN-YunxiNeural` + animated 3-slide studio deck) so you can test the full workflow in **3 seconds** without uploading your own video:

- **Raw Recording**: `34.2s` (includes 5 awkward pauses, 2 filler words `就是说 / 呃`, and 2 stumbled NG retakes)
- **After CutScript Auto Rough-Cut**: `18.6s` (**-45.5% time saved** automatically!)
- Want to customize or regenerate the demo script? Run:
  ```bash
  pip install edge-tts pillow
  python scripts/generate_demo_asset.py
  ```

---

## ⚙️ How It Works (Pipeline)

```mermaid
flowchart LR
    A["Raw Video / Audio"] --> B["FFmpeg Audio & Waveform"]
    B --> C["faster-whisper Word Timestamps"]
    C --> D["3-in-1 Smart Cut Engine"]
    D --> E["Editorial Script + Virtual-EDL Preview"]
    E --> F["MP4 + SRT / FCPXML / EDL / CapCut"]
```

1. **Local Word-Level Transcription**: [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) + Silero VAD extracts word timestamps with automatic CUDA GPU acceleration (falls back cleanly to CPU `int8`).
2. **3-in-1 Smart Rough-Cut Engine**:
   - **Long Silence Removal** with configurable threshold (`0.25s–2.0s`) and breath-preserving **padding** (`0–350ms`).
   - **EN + ZH Filler Cleanup** (`嗯、啊、呃、就是说、um、uh...`) + custom phrase dictionary.
   - **NG / Bad-Take Detection** — offline prefix/similarity detector plus optional **Ollama / DeepSeek / OpenAI-compatible LLM** semantic refinement.
3. **Zero-Render Virtual-EDL Preview**: Clicking any word seeks instantly; toggling playback (`Space`) smoothly skips deleted intervals in real time without waiting for FFmpeg re-encoding.
4. **Studio Export**: Render anti-click crossfaded **MP4** + remapped **SRT**, or export lossless timelines (**FCPXML 1.10**, **CMX 3600 EDL**, **Jianying/CapCut Draft JSON**) straight into your NLE.

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+** (CUDA GPU optional; runs on CPU too)
- **Node.js 18+**
- **FFmpeg** (automatically bundled via `imageio-ffmpeg` if not installed on system `PATH`)

### 1. Clone & Install
```bash
git clone https://github.com/Xiayuxuann/CutScript.git
cd CutScript

# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### 2. Run CutScript

**Native Desktop App (Electron — `.exe` / `.dmg` / `.AppImage`):**
```bash
cd desktop && npm install && npm start
# Build installers: npm run build:win | npm run build:mac | npm run build:linux
```

**Optional FunASR / Paraformer (3–5x faster Chinese ASR):**
```bash
pip install -r backend/requirements-funasr.txt
```

**Docker Compose (single-container, port 8000):**
```bash
docker compose up -d --build
# Open http://localhost:8000
```

**Windows PowerShell (one-click):**
```powershell
.\start.ps1
```

**macOS / Linux:**
```bash
chmod +x start.sh && ./start.sh
```

**Manual (two terminals):**
```bash
# Terminal 1: FastAPI backend (port 8000)
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: React frontend (port 5173)
cd frontend && npm run dev
```

Open **http://localhost:5173** and click **"载入内置口播 Demo"** or drag in your own `MP4 / MOV / MKV / WAV / MP3`!

---

## 📊 Whisper Model Selection Guide

| Model | Disk Size | Approx. VRAM (GPU) | Speed | Recommended Use |
| :--- | :---: | :---: | :---: | :--- |
| `tiny` | ~75 MB | ~1 GB | Fastest | Quick CPU testing / English clips |
| `base` | ~145 MB | ~1 GB | Very Fast | Lightweight daily rough cuts |
| `small` | ~465 MB | ~2 GB | **Balanced (Default)** | Best speed/accuracy balance for EN & ZH |
| `medium` | ~1.5 GB | ~5 GB | Moderate | High-accuracy Chinese / mixed-language speech |
| `large-v3` | ~3.0 GB | ~8 GB | Slower | Broadcast-grade accuracy (RTX GPU recommended) |

---

## ❓ FAQ

<details>
<summary><b>Do I need to install FFmpeg manually?</b></summary>
No. CutScript automatically checks your system <code>PATH</code> first and falls back to the bundled binary provided by <code>imageio-ffmpeg</code>.
</details>

<details>
<summary><b>How do I use a local LLM (Ollama) for NG retake detection?</b></summary>
In the left Inspector sidebar, enable <b>LLM Semantic Enhancement</b>, set Base URL to <code>http://localhost:11434/v1</code>, Model to e.g. <code>qwen2.5:7b</code>, leave API Key empty, and click <b>Re-apply Rules</b>.
</details>

<details>
<summary><b>How do I import exported timelines into DaVinci Resolve or Premiere Pro?</b></summary>
<ul>
  <li><b>DaVinci Resolve</b>: Export <code>.fcpxml</code> → <code>File → Import → Timeline...</code> and point to your original source video.</li>
  <li><b>Final Cut Pro</b>: Export <code>.fcpxml</code> → <code>File → Import → XML...</code>.</li>
  <li><b>Adobe Premiere Pro</b>: Export <code>.edl</code> → <code>File → Import</code> and relink the original source footage.</li>
</ul>
</details>

---

## 🗺️ Roadmap

- [x] Local `faster-whisper` word-level transcription (CUDA / CPU)
- [x] Silence + breath padding, EN/ZH filler cleanup, offline & LLM NG-retake detection
- [x] Pro-NLE editorial script editor, cinema reference monitor & timecode ruler waveform
- [x] Real neural-voiced studio presentation built-in demo (`v0.2.0`)
- [x] Export to MP4 (anti-click audio fade), remapped SRT, FCPXML 1.10, CMX 3600 EDL, Jianying JSON
- [x] Screen-recording silent-wait auto-speedup (`2x–8x` live preview, amber NLE timeline clips, FFmpeg `setpts`, FCPXML `<timeMap>` & CapCut speed export) (`v0.3.0`)
- [x] One-click Studio Voice Denoise & `-14 LUFS` broadcast loudness normalization (`v0.3.0`)
- [x] Single-container `Dockerfile` + `docker-compose.yml` deployment (`v0.3.0`)
- [x] **FunASR / Paraformer** optional native Chinese ASR backend (`requirements-funasr.txt` + auto capability detection) (`v1.0.0`)
- [x] **Multi-Speaker Podcast Diarization** (pure offline 12-dim MFCC voiceprint clustering, talk-time ratios, rename/mute speaker tracks, speaker-labeled SRT & built-in 2-speaker neural Podcast Demo) (`v1.0.0`)
- [x] **Electron Native Desktop App** (`desktop/` packaging for Windows `.exe`, macOS `.dmg`, Linux `.AppImage`) & GitHub Actions CI (`v1.0.0`)

---

## 🇨🇳 中文文档

查看完整的简体中文说明、快捷键表、LLM 配置与达芬奇/Premiere/剪映导回教程，请阅读 👉 [**README_zh.md**](README_zh.md)。

## 🤝 Contributing & License

Contributions, issues, and feature requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).
Licensed under the [MIT License](LICENSE).
