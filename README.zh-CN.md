<p align="right">
  <a href="./README.md"><img src="./assets/flags/us.svg" width="16" align="absmiddle" alt="EN" /> EN</a>
  &nbsp;·&nbsp;
  <a href="./README.pt-BR.md"><img src="./assets/flags/br.svg" width="16" align="absmiddle" alt="PT-BR" /> PT-BR</a>
  &nbsp;·&nbsp;
  <a href="./README.ja.md"><img src="./assets/flags/jp.svg" width="16" align="absmiddle" alt="日本語" /> 日本語</a>
  &nbsp;·&nbsp;
  <img src="./assets/flags/cn.svg" width="16" align="absmiddle" alt="中文" /> <strong>中文</strong>
</p>

# fala-dictate

**单文件 Python 实现的 Windows 全局语音听写工具 — 约 20 MB 内存、待机 0% CPU、零 Electron。**

在任意 Windows 应用（VS Code、Discord、Slack、微信、浏览器、终端）中按下 **`F8`** 开始说话，再按一次 **`F8`**，Gemini Flash 将在 1 秒内完成转写并直接粘贴到光标处。

![fala-dictate preview](assets/preview.png)

---

## 核心优势对比

| 指标 | fala-dictate | 常见 Electron 语音工具 | 本地 Whisper GUI |
| :--- | :--- | :--- | :--- |
| **待机内存** | **~18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **待机 CPU** | **0.0%** (Win32 `GetMessageW`) | 1–5% | 0–2% |
| **10 秒音频体积** | **~30 KB** (16 kHz Opus) | 160–320 KB | 本地缓存 |
| **依赖项** | 2 个 pip 包 (`httpx`, `pyperclip`) + FFmpeg | 完整 Chromium + Node | PyTorch / CUDA |
| **文本风格** | `casual`（聊天口语）与 `formal`（规范标点）热切换 | 付费订阅 | 原始转写 |

---

## 快速开始 (PowerShell)

前置要求：Windows 10/11、Python 3.10+、FFmpeg (`winget install Gyan.FFmpeg`) 及 [Google AI Studio](https://aistudio.google.com/apikey) API Key。

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git; cd fala-dictate; pip install -r requirements.txt; Copy-Item .env.example .env; notepad .env
```

在 `.env` 中填入 `GEMINI_API_KEY`（可选 `FALA_LANGUAGE=zh` 或 `auto`）并启动：

```powershell
python fala.py test    # 录制 2 秒测试麦克风与 Gemini API 延迟
python fala.py start   # 静默后台常驻运行（~20 MB 内存）
```

## 开源协议

[MIT](LICENSE)
