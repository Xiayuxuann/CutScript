# Contributing to CutScript

Thank you for your interest in contributing to **CutScript**! Whether it's a bug fix, a new export format, a better ASR backend (like FunASR/Paraformer), or a UI polish PR, contributions are warmly welcomed.

## Development Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- FFmpeg (auto-bundled via `imageio-ffmpeg` if not installed globally)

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

### 2. Run Locally
```bash
# Terminal 1 — Backend API (http://127.0.0.1:8000)
cd backend
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend Studio (http://localhost:5173)
cd frontend
npm run dev
```

### 3. Regenerate the Built-in Neural-Voiced Demo (Optional)
```bash
pip install edge-tts pillow
python scripts/generate_demo_asset.py
```

## Verification Before Opening a PR

Please make sure both backend tests and frontend typecheck/production build pass:

```bash
# Backend automated pipeline tests
cd backend
pytest tests/test_pipeline.py -v

# Frontend TypeScript check + Vite production build
cd ../frontend
npm run build
```

## Pull Request Guidelines
- Keep PRs focused on a single feature or bug fix.
- Update `README.md` / `README_zh.md` if you add user-facing features or configuration options.
- Include a brief description (and screenshot/GIF for UI changes) in your PR.
