<p align="right">
  <img src="./assets/flags/us.svg" width="16" align="absmiddle" alt="EN" /> <strong>EN</strong>
  &nbsp;·&nbsp;
  <a href="./README.pt-BR.md"><img src="./assets/flags/br.svg" width="16" align="absmiddle" alt="PT-BR" /> PT-BR</a>
  &nbsp;·&nbsp;
  <a href="./README.ja.md"><img src="./assets/flags/jp.svg" width="16" align="absmiddle" alt="日本語" /> 日本語</a>
  &nbsp;·&nbsp;
  <a href="./README.zh-CN.md"><img src="./assets/flags/cn.svg" width="16" align="absmiddle" alt="中文" /> 中文</a>
</p>

# fala-dictate

**Global push-to-toggle voice dictation for Windows in a single Python file — ~20 MB RAM, 0% idle CPU, zero Electron.**

Press **`F8`** in any Windows app (VS Code, Discord, Slack, WhatsApp, browsers, terminals), speak naturally, press **`F8`** again, and your transcription pastes straight at your cursor in under a second via Gemini Flash.

![fala-dictate preview](assets/preview.png)

---

## Why fala-dictate?

Most modern voice dictation apps ship a bundled Chromium/Electron shell that idles at 300–600 MB of RAM and burns background CPU polling hooks. **fala-dictate** uses native Win32 `RegisterHotKey` (blocking message loop, 0% idle CPU), records ultra-compact 24 kbps Opus audio via FFmpeg, transcribes through Gemini Flash, and pastes reliably with Win32 `SendInput`.

| Metric | fala-dictate | Typical Electron Dictation Apps | Local Whisper GUI |
| :--- | :--- | :--- | :--- |
| **Idle RAM** | **~18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **Idle CPU** | **0.0%** (Win32 `GetMessageW`) | 1–5% (renderer + watchers) | 0–2% |
| **Audio Payload (10s)** | **~30 KB** (16 kHz mono Opus) | 160–320 KB WAV/WebM | Local buffer |
| **Dependencies** | 2 pip packages (`httpx`, `pyperclip`) + FFmpeg | Bundled Chromium + Node | PyTorch / CUDA / CTranslate2 |
| **Dictation Styles** | `casual` (DM-friendly) & `formal` (live toggle) | Paid tier / cloud settings | Raw ASR output |
| **Cost** | **BYOK** (Gemini Flash-Lite — pennies per hour) | $10–$15 / month | Free (requires GPU/RAM) |

---

## How It Works

```mermaid
flowchart LR
    A["Press F8 (Any App)"] --> B["Win32 RegisterHotKey"]
    B --> C["FFmpeg DirectShow\n16kHz Mono Opus (.ogg)"]
    C --> D["Press F8 Again"]
    D --> E["Gemini Flash API\n(Primary + Fallback)"]
    E --> F{"Mode?"}
    F -- "casual" --> G["DM Cleanup\n(No trailing period / em-dash)"]
    F -- "formal" --> H["Clean Punctuation"]
    G --> I["Clipboard + Win32 SendInput\n(Ctrl+V at Cursor)"]
    H --> I
```

- **Audio cues (soft Win32 beeps):**
  - High beep (`880 Hz`): recording started
  - Mid beep (`540 Hz`): recording stopped, transcribing
  - Bright chime (`1046 Hz`): pasted at cursor
  - Low double-beep (`260 / 220 Hz`): error (see `fala.log`)

---

## Quickstart

### Prerequisites
- **Windows 10 / 11**
- **Python 3.10+**
- **FFmpeg** available in `PATH` (`winget install Gyan.FFmpeg`)
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

### 1-Command Setup (PowerShell)

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git; cd fala-dictate; pip install -r requirements.txt; Copy-Item .env.example .env; notepad .env
```

Add your `GEMINI_API_KEY` in `.env`, save, and launch:

```powershell
python fala.py test    # Verify mic + Gemini API with a 2-second clip
python fala.py start   # Launch silent background daemon (~20 MB RAM)
```

Press **`F8`** anywhere to start speaking, and **`F8`** again to transcribe and paste.

---

## CLI Commands

| Command | Description |
| :--- | :--- |
| `python fala.py start` | Launch background daemon silently (`pythonw.exe`) |
| `python fala.py stop` | Stop the running daemon |
| `python fala.py status` | Print PID, RAM footprint, active hotkey, language, and mode |
| `python fala.py test` | Record a 2-second self-test clip and verify API latency |
| `python fala.py mode casual` | Switch live to natural chat/DM style (no restart needed) |
| `python fala.py mode formal` | Switch live to standard punctuation style (no restart needed) |
| `python fala.py fg` | Run in foreground with live console logs |
| `python fala.py autostart on` | Register silent Windows Startup launcher (`.vbs`) |
| `.\install_autostart.ps1` | Install a Windows Startup shortcut (`.lnk`); use `-Uninstall` to remove |

---

## Configuration (`.env`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *(required)* | Your Google Gemini API key |
| `FALA_LANGUAGE` | `auto` | Language preset: `auto` (detects any spoken language), `en`, `pt-br`, or any language code (e.g. `es`, `fr`, `de`) |
| `FALA_MODE` | `casual` | Default dictation style: `casual` (chat/DM rhythm, no trailing period) or `formal` (standard punctuation) |
| `FALA_HOTKEY` | `F8` | Global toggle hotkey — supports function keys (`F1`–`F24`) and combos (`Alt+F8`, `Ctrl+Shift+Space`, etc.) |
| `FALA_MODEL` | `gemini-2.5-flash-lite` | Primary Gemini model for low-latency transcription |
| `FALA_FALLBACK_MODEL` | `gemini-2.5-flash` | Automatic fallback model if the primary returns an error |
| `FALA_CUSTOM_VOCAB` | *(empty)* | Comma-separated technical terms or proper nouns to spell accurately (e.g. `PyTorch,FastAPI,kubectl`) |
| `FALA_MIC` | *(auto-detect)* | Optional DirectShow microphone name override |
| `FALA_MAX_SECONDS` | `120` | Safety watchdog limit per recording |

---

## Troubleshooting

- **`FFmpeg not found in PATH`**
  Install FFmpeg via `winget install Gyan.FFmpeg`, then open a new terminal so `PATH` refreshes.

- **`No DirectShow audio input detected` or wrong microphone picked**
  List your exact DirectShow audio device names:
  ```powershell
  ffmpeg -list_devices true -f dshow -i dummy
  ```
  Copy the quoted audio device name into `.env`:
  ```env
  FALA_MIC=Microphone (USB Audio Device)
  ```

- **`Could not register global hotkey 'F8'`**
  Another application (e.g. debugger or screen recorder) already registered `F8`. Change `FALA_HOTKEY` in `.env` (for example `F9` or `Alt+F8`) and restart with `python fala.py stop` then `python fala.py start`.

- **Text didn't paste into an elevated (Administrator) window**
  Windows UIPI blocks `SendInput` from a normal process into an Administrator window. The transcription is still copied to your clipboard — press `Ctrl+V` manually, or run `fala.py` at the same privilege level.

- **Check runtime logs**
  Inspect `fala.log` in the project directory or run `python fala.py fg` to watch events live.

---

## License

[MIT](LICENSE)
