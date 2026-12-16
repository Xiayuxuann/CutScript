<div align="center">

# ✂️ CutScript

**像编辑文档一样剪视频 —— 100% 本地离线、免费开源的 AI 口播 & 录屏智能粗剪工作台。**

自动识别并切除**长静音、中英文口癖、说错重录的 NG 片段**；零渲染等待实时跳切预览；一键导出防爆音 **MP4**、自动对齐 **SRT 字幕**，或无损导出 **DaVinci Resolve / Final Cut Pro (FCPXML)**、**Premiere Pro (EDL)** 与 **剪映 / CapCut 草稿工程**。

[![Release](https://img.shields.io/badge/Release-v1.0.0-E85D2A.svg)](CHANGELOG.md)
[![CI](https://github.com/Xiayuxuann/CutScript/actions/workflows/ci.yml/badge.svg)](https://github.com/Xiayuxuann/CutScript/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3f3f46.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3b82f6.svg)](https://www.python.org/)
[![React 19 + TypeScript](https://img.shields.io/badge/Frontend-React%2019%20%2B%20TS-06b6d4.svg)](https://react.dev/)
[![Local First](https://img.shields.io/badge/隐私安全-100%25%20本地运行-10b981.svg)](#)

[**English**](README.md) · [**简体中文**](README_zh.md) · [**界面预览**](#-界面预览) · [**快速上手**](#-快速上手) · [**更新日志**](CHANGELOG.md) · [**参与贡献**](CONTRIBUTING.md)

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
| **专业非编可视化工作台** | ✅ 无框文稿 + NLE 波形轨 | ✅ | ❌ 纯命令行 |
| **静音切除 + 气口留白** | ✅ 毫秒级阈值与 Padding 调节 | ✅ | ✅ |
| **中英文口癖词清理** | ✅ 内置中英词库 + 自定义词 | ✅（中文较弱） | ❌ |
| **重录 NG 废片智能识别** | ✅ 离线启发式 + 可选本地/云端 LLM | ✅ 仅付费版 | ❌ |
| **零渲染实时跳切预览** | ✅ 虚拟时间轴瞬移跳切 | ✅ | ❌ |
| **无损导出专业工程文件** | ✅ **FCPXML / EDL / 剪映 JSON** | 高价档位 | 部分支持 |
| **剪辑后自动重排字幕** | ✅ 自动重映射时间戳输出 SRT | ✅ | ❌ |

---

## 📸 界面预览

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/cutscript-podcast-preview.png" alt="CutScript 双人播客声纹分离工作台" width="100%" />
      <p align="center"><sub><b>双人播客声纹分离</b> — 纯离线 12 维 MFCC 说话人轨道、发言占比条与单人一键静音</sub></p>
    </td>
    <td width="50%">
      <img src="docs/assets/cutscript-export-modal.png" alt="CutScript 多格式导出面板" width="100%" />
      <p align="center"><sub><b>多格式无损导出 & 音频母带</b> — 录音棚降噪 + -14 LUFS、达芬奇 FCPXML、Premiere EDL、剪映与 SRT</sub></p>
    </td>
  </tr>
  <tr>
    <td colspan="2">
      <img src="docs/assets/cutscript-launcher.png" alt="CutScript 工程启动器" width="100%" />
      <p align="center"><sub><b>桌面级工程管理器</b> — Whisper / FunASR 双引擎切换、CUDA 自动检测、单人口播与双人播客内置 Demo</sub></p>
    </td>
  </tr>
</table>

---

## 🎙️ 内置真实 AI 人声口播演示（3 秒上手）

仓库内置了一段**零版权、真实神经网络中文人声**的演播室口播演示素材（`backend/assets/demo_talking_head.mp4`，由开源 `edge-tts · zh-CN-YunxiNeural` 合成真实语音并配齐 3 页演示 PPT 与声波监看画面）：

- **原始素材时长**：`34.2 秒`（包含 5 段冷场停顿、2 处口头禅「就是说 / 呃」、以及 2 遍说卡壳重录的 NG 废片）
- **CutScript 一键粗剪后**：`18.6 秒`（**自动省时 45.5%**，保留全部干货与自然气口！）
- 想自定义口播台词或重新生成演示素材？只需运行：
  ```bash
  pip install edge-tts pillow
  python scripts/generate_demo_asset.py
  ```

---

## ⚙️ 处理流水线

```mermaid
flowchart LR
    A["原始视频 / 音频"] --> B["FFmpeg 抽音 & 波形计算"]
    B --> C["faster-whisper 词级时间戳"]
    C --> D["三合一智能粗剪引擎"]
    D --> E["无框文稿 + 虚拟跳切预览"]
    E --> F["MP4 + SRT / FCPXML / EDL / 剪映"]
```

---

## ✨ 核心特性

- **🎙️ 本地词级精准语音转录**
  - 内置 [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) + Silero VAD，自动检测 **CUDA GPU** 加速（无独显自动平滑降级到 CPU `int8`）。
- **🧠 三合一智能粗剪引擎**
  1. **长静音切除**：可调触发阈值（`0.25s–2.0s`）与**前后气口留白 Padding**（`0–350ms`），告别“机关枪式”窒息剪辑。
  2. **中英文口癖清理**：自动标出 `嗯、啊、呃、就是说、然后呢、um、uh` 等填充词，支持自定义个人口头禅词库。
  3. **重录 NG 废片检测**：开箱即用支持**纯离线前缀与语义相似度检测**，同时支持在侧边栏一键接入本地 **Ollama** 或 **DeepSeek / OpenAI** 等兼容接口进行深度语义判别。
- **📝 专业非编工作台与时间轴**
  - 左侧等宽时间码槽 + 连续排版的无框文稿画布，直观区分「静音停顿」「口癖词」「`NG RETAKE` 重录废片」。
  - 底部 Canvas 非编时间轴自带**时间码标尺、真实人声振幅波形、保留片段高亮轨、信号橙播放头与悬停时间预览线**。
- **🎬 5 种工业级导出格式**
  - **MP4 成片**（自动加 `0–60ms` 接缝音频淡化，彻底消除“咔哒”爆音）、**重映射 SRT 字幕**、**FCPXML 1.10（达芬奇 / Final Cut Pro）**、**CMX 3600 EDL（Premiere Pro）** 与 **剪映草稿 JSON**。

---

## 🚀 快速上手

### 环境要求
- **Python 3.10+**（有 NVIDIA 显卡会自动启用 CUDA 加速，CPU 同样可直接运行）
- **Node.js 18+**
- **FFmpeg**（如系统未配置环境变量，后端会自动通过 `imageio-ffmpeg` 使用内置二进制，零配置开箱即用）

### 1. 克隆并安装依赖
```bash
git clone https://github.com/Xiayuxuann/CutScript.git
cd CutScript

# 安装后端依赖（建议使用虚拟环境或 Conda）
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install
```

### 2. 启动 CutScript

**方式 E — 打包为桌面端安装包（Electron `.exe` / `.dmg` / `.AppImage`）：**
```bash
cd desktop && npm install && npm start
# 打包安装包：npm run build:win | npm run build:mac | npm run build:linux
```

**可选：启用阿里 FunASR / Paraformer 中文极速引擎（比 Whisper 中文快 3–5 倍）：**
```bash
pip install -r backend/requirements-funasr.txt
```

**方式 A — Docker Compose 一键部署（单容器，端口 8000）：**
```bash
docker compose up -d --build
# 浏览器打开 http://localhost:8000
```

**方式 B — Windows 一键启动脚本（本地开发/GPU 推荐）：**
```powershell
.\start.ps1
```

**方式 C — macOS / Linux 一键启动：**
```bash
chmod +x start.sh && ./start.sh
```

**方式 D — 手动分终端启动：**
```bash
# 终端 1：启动 FastAPI 后端（端口 8000）
cd backend && uvicorn app.main:app --reload --port 8000

# 终端 2：启动 React 前端工作台（端口 5173）
cd frontend && npm run dev
```

打开浏览器访问 **http://localhost:5173**，点击 **「载入内置口播 Demo」** 立即体验真实人声粗剪，或直接拖入你的 `MP4 / MOV / MKV / WAV / MP3` 素材！

---

## 📊 Whisper 本地模型选型建议

| 模型规格 | 磁盘占用 | 显存占用（GPU） | 速度 | 推荐场景 |
| :--- | :---: | :---: | :---: | :--- |
| `tiny` | ~75 MB | ~1 GB | 极快 | 纯 CPU 快速测试、英文短素材 |
| `base` | ~145 MB | ~1 GB | 很快 | 日常轻量粗剪 |
| `small` | ~465 MB | ~2 GB | **均衡（默认推荐）** | 中英文口播速度与精度最佳平衡 |
| `medium` | ~1.5 GB | ~5 GB | 中等 | 高精度中文口播、中英混说技术教程 |
| `large-v3` | ~3.0 GB | ~8 GB | 较慢 | 广播级精度（建议 RTX 显卡开启 CUDA） |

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
| **底部时间轴单击 / 悬停** | 快速定位播放头并实时预览时间码 |

---

## 🤖 进阶：配置 LLM 深度语义判别 NG 重录

在左侧 **粗剪检查器 → 重录 NG 片段检测** 中打开 **「接入 LLM 语义增强」**：

- **本地 Ollama（100% 离线免费）**：Base URL 填 `http://localhost:11434/v1`，Model 填 `qwen2.5:7b`，API Key 留空。
- **DeepSeek / OpenAI 兼容 API**：Base URL 填 `https://api.deepseek.com/v1`，Model 填 `deepseek-chat`，填入你的 API Key。

配置完成后点击底部 **「重新应用规则」** 即可生效。

---

## 🎬 导回专业剪辑软件指南

- **DaVinci Resolve（达芬奇）**：导出 `.fcpxml` → `文件 (File) → 导入 (Import) → 时间线 (Timeline)...`，指向原视频即可无损还原全部剪辑点。
- **Final Cut Pro**：导出 `.fcpxml` → `文件 → 导入 → XML...`。
- **Adobe Premiere Pro**：导出 `.edl` → `文件 → 导入`，选择 `.edl` 后重新链接原始素材。
- **剪映 / CapCut**：导出 `.json` 草稿蓝图，用于对接剪映草稿轨道。
- **直接发视频**：导出 `.mp4`（防爆音淡化）+ `.srt`（自动对齐字幕）。

---

## ❓ 常见问题（FAQ）

<details>
<summary><b>1. 我电脑里没装 FFmpeg 也能运行吗？</b></summary>
可以！CutScript 会先查找系统环境变量中的 <code>ffmpeg</code>，如果没找到，会自动使用 <code>imageio-ffmpeg</code> 内置的 FFmpeg 可执行文件，真正零配置上手。
</details>

<details>
<summary><b>2. 没有独立显卡（只有 CPU）能不能跑？</b></summary>
完全可以。后端会自动识别是否存在可用 CUDA 设备；无独显时自动切换为 CPU <code>int8</code> 量化模式，推荐选择 <code>tiny</code> / <code>base</code> / <code>small</code> 模型。
</details>

<details>
<summary><b>3. 为什么剪辑导出后不会出现“咔哒”电流爆音？</b></summary>
导出 MP4 时，FFmpeg 会在每一个保留片段的入点与出点自动添加可调时长（默认 <code>20ms</code>）的音频微淡入淡出，并叠加气口留白（Padding），保证听感顺滑自然。
</details>

---

## 🧪 运行自动化测试

```bash
cd backend
pytest tests/test_pipeline.py -v
```

---

## 🗺️ 路线图

- [x] 本地 `faster-whisper` 词级时间戳转录（自动 CUDA / CPU）
- [x] 静音气口留白 + 中英文口癖清理 + 离线/LLM 重录 NG 检测
- [x] 专业非编视觉工作台 + 无框流式文稿 + 时间码标尺波形轨
- [x] 内置真实神经网络人声口播演示素材与生成脚本（`v0.2.0`）
- [x] 导出防爆音 MP4、重映射 SRT、FCPXML 1.10、EDL、剪映草稿 JSON
- [x] **录屏教程专属**：无声等待片段自动 `2x–8x` 丝滑快进（支持实时快进预览、时间轴琥珀色快进轨、FCPXML `<timeMap>` 与剪映变速导出）（`v0.3.0`）
- [x] **一键录音棚级人声降噪 + `-14 LUFS` 响度标准化**（去底噪/高通滤波/人声压缩/EBU R128 广播响度）（`v0.3.0`）
- [x] **Docker Compose 单容器一键部署**（`Dockerfile` + `docker-compose.yml` + 生产静态资源托管）（`v0.3.0`）
- [x] **FunASR / Paraformer 中文极速引擎可选**（原生适配 `paraformer-zh + fsmn-vad + ct-punc` + 启动器双引擎自动探测）（`v1.0.0`）
- [x] **多轨播客声纹分离与说话人管理**（零依赖纯离线 12 维 MFCC 声纹聚类、发言时长占比、轨道重命名/一键静音、说话人前缀 SRT 与内置双人播客 Demo）（`v1.0.0`）
- [x] **Electron 原生桌面客户端打包**（`desktop/` 支持 Windows `.exe` / macOS `.dmg` / Linux `.AppImage`）与 GitHub Actions 自动 CI（`v1.0.0`）

---

## 🤝 参与贡献 & 开源协议

欢迎提交 Issue、PR 或分享你的剪辑工作流建议（详见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [CHANGELOG.md](CHANGELOG.md)）。如果 CutScript 帮你省下了剪片时间，欢迎点个 **Star ⭐** 支持！

本项目基于 [MIT License](LICENSE) 开源。
