# Changelog

All notable changes to **CutScript** will be documented in this file.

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
