# Changelog

All notable changes to **CutScript** will be documented in this file.

## [v1.0.0] - 2026-12-16

### Added
- **Optional FunASR / Paraformer Native Chinese ASR Backend**:
  - Added `funasr` (`paraformer-zh` + `fsmn-vad` + `ct-punc`) adapter in `transcriber.py`, optional `backend/requirements-funasr.txt`, `GET /api/capabilities` hardware/backend discovery, and an ASR Engine selector + CUDA GPU badge in the Project Launcher.
- **Offline Multi-Speaker Podcast Diarization**:
  - Built a zero-token, pure-NumPy 12-dim MFCC + pitch-band acoustic speaker diarizer (`backend/app/services/diarizer.py`) with automatic silhouette-based speaker splitting.
  - Added `POST /api/projects/{id}/diarize`, `PATCH /api/projects/{id}/speakers`, Inspector Speaker Tracks panel (editable speaker labels, talk-time % bars, one-click mute/unmute speaker track), colored speaker badges in the editorial transcript, and speaker-prefixed SRT export (`[主持人]` / `[嘉宾 · 林夏]`).
  - Added a built-in **2-Speaker Neural Podcast Demo** (`backend/assets/demo_podcast.mp4`, dual-camera split-screen monitor with `zh-CN-YunxiNeural` Host + `zh-CN-XiaoxiaoNeural` Guest) and reproducible generator `scripts/generate_podcast_demo.py`.
- **Electron Desktop App Packaging & GitHub Actions CI**:
  - Added `desktop/` Electron shell (`main.js`, `preload.js`, `package.json`, `desktop/README.md`) configured with `electron-builder` for Windows NSIS `.exe`, macOS `.dmg`, and Linux `.AppImage`.
  - Added `.github/workflows/ci.yml` running backend `pytest` + frontend `tsc -b && vite build` automatically on every push and PR.

## [v0.3.0] - 2026-12-16

### Added
- **Screen-Recording Silent-Wait Auto-Speedup (2x–8x)**:
  - New Inspector toggle ("录屏等待自动快进") with `2x / 4x / 6x / 8x` speed selector and minimum wait duration slider.
  - Live Virtual-EDL player automatically boosts `playbackRate`, mutes silent waiting audio, and shows a `FAST-FORWARD 4x` monitor HUD during speedup spans.
  - NLE Timeline displays amber `4x` fast-forward blocks alongside green speech clips (`5 CLIPS · 4 FAST-FWD`).
  - Full multi-format speedup export: FFmpeg `setpts` MP4 rendering, speed-adjusted SRT timestamp remapping, DaVinci/FCP `FCPXML <timeMap>` nodes, and Jianying/CapCut `speed` segments.
- **One-Click Studio Voice Enhancement & `-14 LUFS` Loudness Normalization**:
  - Added **Studio Voice Denoise** (`highpass` + `afftdn` spectral noise reduction + vocal dynamic compressor) and **Broadcast Loudness Normalization** (`loudnorm=I=-14:TP=-1.5:LRA=11`) directly in the MP4 Export Modal.
- **Docker Compose Single-Container Deployment**:
  - Added multi-stage `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and FastAPI static hosting for `frontend/dist` so CutScript launches cleanly on port `8000` with `docker compose up -d`.
- **Expanded Automated Test Coverage**:
  - Added `test_screen_recording_speedup_and_studio_audio_mastering` validating speedup timeline math, FCPXML `<timeMap>`, Jianying speed JSON, and real FFmpeg fast-forward + denoised `-14 LUFS` MP4 rendering.

## [v0.2.0] - 2026-12-16

### Added
- **Real Neural-Voiced Built-in Demo Asset**: Replaced synthetic tone demo with a real Chinese talking-head studio presentation (`backend/assets/demo_talking_head.mp4`, generated via open-source `edge-tts` `zh-CN-YunxiNeural` + animated 3-slide studio deck + voice-reactive waveform monitor) and exact word-level transcript (`demo_transcript.json`).
- **Reusable Demo Generator Script**: Added `scripts/generate_demo_asset.py` so contributors can regenerate or customize the neural-voiced demo asset anytime.
- **Complete Bilingual Documentation**: Added full Chinese documentation (`README_zh.md`), `CHANGELOG.md`, `CONTRIBUTING.md`, architecture Mermaid pipeline diagram, Whisper model/VRAM guide, and multi-view screenshot gallery (Launcher, Studio Editor, Export Modal).

### Changed
- **Authentic Pro-NLE UI Redesign**: Overhauled the entire workspace away from generic SaaS gradients into a calibrated studio charcoal NLE interface (`#111214` / `#16171A` / `#E85D2A` signal-orange accents):
  - Borderless continuous editorial transcript canvas with left monospace timecode gutter and `NG RETAKE` hairline markers.
  - Custom NLE micro toggle switches and hairline scrub sliders in the Inspector sidebar.
  - Real NLE magnetic timeline (`WaveformTimeline`) with a precision timecode ruler (`00:00`–`00:30`), downward-capped signal-orange playhead needle, and hover scrub timecode preview.
  - Cinema reference monitor (`VideoPlayer`) with `Space` play/pause shortcut and tactile transport deck.
  - Clean desktop-style two-column Project Launcher (`UploadLanding`).

## [v0.1.0] - 2026-12-14

### Added
- Initial release of CutScript local AI rough-cut studio.
- FastAPI backend with `faster-whisper` word-level ASR (CUDA / CPU), Silero VAD, and zero-config FFmpeg fallback (`imageio-ffmpeg`).
- 3-in-1 smart rough-cut analyzer: silence detection with breath padding, EN/ZH filler word cleanup, and offline + optional OpenAI-compatible/Ollama LLM NG-retake detection.
- React 19 + TypeScript + Tailwind CSS interactive document-style video editor with virtual-EDL skip-cut playback and Undo/Redo history.
- 5 export formats: anti-click crossfaded MP4, remapped SRT subtitles, DaVinci/FCP `FCPXML 1.10`, Premiere `CMX 3600 EDL`, and Jianying/CapCut draft JSON.
- Automated end-to-end `pytest` test suite and Windows/Unix launch scripts (`start.ps1`, `start.sh`).
