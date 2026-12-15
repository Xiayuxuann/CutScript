<div align="center">

# ✂️ CutScript

**像编辑文档一样剪视频 —— 100% 本地离线、免费开源的 AI 口播 & 录屏智能粗剪工作台。**

自动识别并切除**长静音、中英文口癖、说错重录的 NG 片段**；零渲染等待实时跳切预览；一键导出防爆音 **MP4**、自动对齐 **SRT 字幕**，或无损导出 **DaVinci Resolve / Final Cut Pro (FCPXML)**、**Premiere Pro (EDL)** 与 **剪映 / CapCut 草稿工程**。

[![License: MIT](https://img.shields.io/badge/License-MIT-E85D2A.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![React 19 + TypeScript](https://img.shields.io/badge/Frontend-React%2019%20%2B%20TS-61dafb.svg)](https://react.dev/)
[![Local First](https://img.shields.io/badge/隐私安全-100%25%20本地运行-10b981.svg)](#)

[**English**](README.md) · [**简体中文**](README_zh.md) · [**快速上手**](#-快速上手) · [**导回剪辑软件**](#-导回专业剪辑软件指南) · [**开发路线图**](#-路线图)

<br />

<img src="docs/assets/cutscript-studio-preview.png" alt="CutScript 专业非编工作台预览" width="100%" />

</div>

---

## 为什么做 CutScript？

录口播、技术教程、播客或产品演示时，**80% 的时间都消耗在极其枯燥的粗剪上**：一段段听录音、手动删掉冷场停顿、剪掉“嗯/啊/呃/就是说”等口头禅，以及最让人崩溃的——**一句话卡壳重录了三遍，还得手动挑出最后一遍完整的**。

- 商业软件（**Descript / Gling / TimeBolt**）动辄 **$15~$30 / 月**，限制每月处理时长，强制把原始素材上传到云端，且对中文口癖与重录识别普遍水土不服。
- 传统开源脚本（如 `auto-editor`）只有命令行，仅靠音量切静音，**看不懂语义**，也没法“看着文字删视频”。

**CutScript 的定位很纯粹：专注把前 80% 的粗剪做到极致，然后无缝交给你的主力剪辑软件做精剪。**

| 能力对比 | **CutScript（开源免费）** | Descript / Gling / TimeBolt | `auto-editor`（CLI） |
| :--- | :---: | :---: | :---: |
| **价格与授权** | **永久免费（MIT）** | $15–$30 / 月订阅 | 免费 |
| **100% 本地离线与隐私** | ✅ 本地 Whisper + FFmpeg | ❌ 强制上传云端 | ✅ |
| **专业非编可视化工作台** | ✅ 像改 Word 一样删词剪片 | ✅ | ❌ 纯命令行 |
| **静音切除 + 气口留白** | ✅ 毫秒级阈值与 Padding 调节 | ✅ | ✅ |
| **中英文口癖词清理** | ✅ 内置中英词库 + 自定义词 | ✅（中文较弱） | ❌ |
| **重录 NG 废片智能识别** | ✅ 离线启发式 + 可选本地/云端 LLM | ✅ 仅付费版 | ❌ |
| **零渲染实时跳切预览** | ✅ 虚拟时间轴瞬移跳切 | ✅ | ❌ |
| **无损导出专业工程文件** | ✅ **FCPXML / EDL / 剪映 JSON** | 高价档位 | 部分支持 |
| **剪辑后自动重排字幕** | ✅ 自动重映射时间戳输出 SRT | ✅ | ❌ |

---

## ✨ 核心特性

- **🎙️ 本地词级精准语音转录**
  - 内置 [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) + Silero VAD，自动检测 **CUDA GPU** 加速（无独显自动平滑降级到 CPU `int8`）。
  - 支持 `tiny` / `base` / `small` / `medium` / `large-v3` 多档模型与中/英/日/自动检测。
- **🧠 三合一智能粗剪引擎**
  1. **长静音切除**：可调触发阈值（`0.25s–2.0s`）与**前后气口留白 Padding**（`0–350ms`），告别“机关枪式”窒息剪辑。
  2. **中英文口癖清理**：自动标出 `嗯、啊、呃、就是说、然后呢、um、uh` 等填充词，支持自定义个人口头禅词库。
  3. **重录 NG 废片检测**：开箱即用支持**纯离线前缀与语义相似度检测**，同时支持在侧边栏一键接入本地 **Ollama** 或 **DeepSeek / OpenAI** 等兼容接口进行深度语义判别。
- **📝 无框流式文稿剪辑体验**
  - 左侧等宽时间码槽 + 连续排版的文稿画布，直观区分「静音停顿」「口癖词」「`NG RETAKE` 重录废片」。
  - **单击**任意词跳转视频对应毫秒，**双击或右键**划除/恢复单个词段，悬停段落可一键切除/恢复整句，完整支持 `Ctrl+Z` / `Ctrl+Y` 撤销重做。
- **⚡ 零等待实时跳切监看 + NLE 波形时间轴**
  - 无需预先渲染，开启「跳切预览」后播放器自动瞬移跳过所有已划除的废片区间，所见即所得感受成片节奏。
  - 底部专业非编时间轴自带**时间码标尺、音频振幅波形、保留片段高亮轨、信号橙播放头与悬停时间预览线**。
- **🎬 5 种工业级导出格式**
  - **MP4 成片**：FFmpeg 拼接，接缝自动加入 `0–60ms` 音频淡入淡出（彻底消除剪切处“咔哒”爆音）。
  - **SRT 同步字幕**：时间戳自动按删减后的新时间轴重新映射对齐。
  - **FCPXML 1.10**：直接导入 **DaVinci Resolve（达芬奇）** 与 **Final Cut Pro**，保留原画质零压缩损失。
  - **CMX 3600 EDL**：通用标准剪辑表，支持 **Adobe Premiere Pro** / Avid 等非编软件。
  - **剪映 / CapCut 草稿 JSON**：微秒级轨道时间轴蓝图。
- **🎁 内置 3 秒免素材体验 Demo**
  - 启动后点击「载入内置口播 Demo」，无需准备视频即可体验完整静音/口癖/NG 重录剪辑与导出流程。

---

## 🚀 快速上手

### 环境要求
- **Python 3.10+**（有 NVIDIA 显卡会自动启用 CUDA 加速，CPU 同样可直接运行）
- **Node.js 18+**
- **FFmpeg**（如系统未配置环境变量，后端会自动通过 `imageio-ffmpeg` 使用内置二进制，零配置开箱即用）

### 1. 克隆仓库
```bash
git clone https://github.com/Xiayuxuann/CutScript.git
cd CutScript
```

### 2. 安装后端与前端依赖
```bash
# 安装后端依赖（建议使用虚拟环境或 Conda）
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install
```

### 3. 启动 CutScript

**方式 A — Windows 一键启动脚本（推荐）：**
```powershell
.\start.ps1
```

**方式 B — macOS / Linux 一键启动：**
```bash
chmod +x start.sh
./start.sh
```

**方式 C — 手动分终端启动：**
```bash
# 终端 1：启动 FastAPI 后端（端口 8000）
cd backend
uvicorn app.main:app --reload --port 8000

# 终端 2：启动 React 前端工作台（端口 5173）
cd frontend
npm run dev
```

打开浏览器访问 **http://localhost:5173**，点击 **「载入内置口播 Demo」** 立即体验，或直接拖入你的 `MP4 / MOV / MKV / WAV / MP3` 素材！

---

## ⌨️ 工作台交互与快捷键

| 操作 / 快捷键 | 功能说明 |
| :--- | :--- |
| **单击文稿任意词** | 跳转视频与时间轴播放头至该词发声位置 |
| **双击 / 右键点击词段** | 切换「划除（导出时切除）」与「保留」状态 |
| **点击静音标记 (`··· 1.5s`)** | 快速切换该段停顿是切除还是保留 |
| **悬停句子右侧按钮** | 一键切除或恢复整句话（包括 NG 重录整句） |
| `Space` | 播放 / 暂停（开启跳切预览时自动跳过废片） |
| `Ctrl + Z` / `Cmd + Z` | 撤销上一次文稿剪辑操作 |
| `Ctrl + Y` / `Ctrl + Shift + Z` | 重做操作 |
| **底部时间轴单击 / 悬停** | 快速拖拽定位播放头并实时预览时间码 |

---

## 🤖 进阶：配置 LLM 深度语义判别 NG 重录

CutScript 默认采用**纯离线启发式算法**识别重录片段，已经能覆盖绝大多数“说卡壳了重头再来”的场景。如果你的口播包含大量“换种说法重新表达同一意思”的高级重录，可以在左侧 **粗剪检查器 → 重录 NG 片段检测** 中打开 **「接入 LLM 语义增强」**：

- **本地 Ollama（100% 离线免费）**
  - Base URL：`http://localhost:11434/v1`
  - Model：`qwen2.5:7b`（或你本地已拉取的任意模型）
  - API Key：留空即可
- **DeepSeek / OpenAI / 任意 OpenAI 兼容 API**
  - Base URL：例如 `https://api.deepseek.com/v1`
  - Model：例如 `deepseek-chat`
  - API Key：填入你的 Key

配置完成后点击底部 **「重新应用规则」** 即可。

---

## 🎬 导回专业剪辑软件指南

在工作台右上角点击 **「导出」** 后，可按你的后期流程选择对应工程文件：

- **DaVinci Resolve（达芬奇）**：导出 `.fcpxml` → 在达芬奇菜单栏点击 `文件 (File) → 导入 (Import) → 时间线 (Timeline)...` 选择该文件，并指向你的原视频即可无损还原全部剪辑点。
- **Final Cut Pro**：导出 `.fcpxml` → `文件 → 导入 → XML...`。
- **Adobe Premiere Pro**：导出 `.edl` → `文件 → 导入`，选择 `.edl` 文件后按提示重新链接原始媒体素材。
- **剪映 / CapCut**：导出 `.json` 草稿时间轴蓝图，用于对接剪映草稿目录或二次自动化脚本。
- **直接发视频**：导出 `.mp4`（已自动做接缝防爆音淡化）+ `.srt`（时间戳已按精剪后成片重映射对齐）。

---

## 🏗️ 项目结构

```text
CutScript/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI 接口路由与媒体流服务
│   │   ├── config.py                # 路径配置、中英口癖词库与 FFmpeg 自动探测
│   │   ├── models.py                # Pydantic 时间轴与工程数据模型
│   │   └── services/
│   │       ├── media.py             # FFmpeg 探测、波形提取、防爆音 MP4 拼接渲染
│   │       ├── transcriber.py       # faster-whisper 本地词级时间戳转录引擎
│   │       ├── analyzer.py          # 静音 / 口癖 / NG 重录三合一分析引擎
│   │       ├── exporter.py          # MP4 / 重映射 SRT / FCPXML / EDL / 剪映导出
│   │       └── project_store.py     # 本地 JSON 工程存储与内置 Demo 生成器
│   └── tests/
│       └── test_pipeline.py         # 全链路自动化测试（pytest）
├── frontend/
│   └── src/
│       ├── App.tsx                  # 工作台状态管理与 Undo/Redo 历史栈
│       └── components/
│           ├── UploadLanding.tsx    # 桌面风工程管理器与素材导入
│           ├── Header.tsx           # 顶部导航、省时时间码与导出入口
│           ├── SmartCutSidebar.tsx  # 粗剪检查器（微动开关、细线滑杆、LLM 配置）
│           ├── TranscriptEditor.tsx # 无框流式文稿剪辑区
│           ├── VideoPlayer.tsx      # 暗室监看窗与实时虚拟跳切播控台
│           ├── WaveformTimeline.tsx # 带时间码标尺的 Canvas 非编波形时间轴
│           └── ExportModal.tsx      # 多格式导出面板
├── docs/assets/                     # README 展示截图
├── start.ps1 / start.sh             # 一键启动脚本
├── README.md                        # English README
└── README_zh.md                     # 简体中文文档
```

---

## 🧪 运行自动化测试

```bash
cd backend
pytest tests/test_pipeline.py -v
```

测试将完整验证：静音/口癖/NG 重录算法、内置 Demo 视频生成、SRT 时间戳重映射、FCPXML 1.10 解析、CMX 3600 EDL、剪映草稿 JSON 以及真实 FFmpeg 剪辑 MP4 渲染。

---

## 🗺️ 路线图

- [x] 本地 `faster-whisper` 词级时间戳转录（自动 CUDA / CPU）
- [x] 静音气口留白 + 中英文口癖清理 + 离线/LLM 重录 NG 检测
- [x] 无框流式文稿剪辑 + 零渲染实时跳切预览 + NLE 时间码波形轨
- [x] 导出防爆音 MP4、重映射 SRT、FCPXML 1.10、EDL、剪映草稿 JSON
- [ ] **录屏教程专属**：无声静止等待画面自动 4x–8x 丝滑快进（等待编译/加载不再手剪）
- [ ] **一键录音棚级人声降噪**：集成开源本地降噪与响度标准化（`-14 LUFS`）
- [ ] **FunASR / Paraformer 引擎可选**：进一步提升超长中文口播识别速度与字级精度
- [ ] **一键桌面安装包**（Tauri / Electron）与 Docker Compose 镜像

---

## 🤝 参与贡献 & 开源协议

欢迎提交 Issue、PR 或分享你的剪辑工作流建议！如果这个项目帮你省下了剪片时间，欢迎点个 **Star ⭐** 支持一下。

本项目基于 [MIT License](LICENSE) 开源。
