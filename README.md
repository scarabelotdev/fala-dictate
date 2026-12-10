# fala-dictate

Single-file Windows voice dictation daemon (`fala.py`). Press `F8` in any application to start recording, press `F8` again to stop, transcribe via Gemini Flash, and paste at the cursor.

Uses a blocking Win32 `GetMessageW` loop with `RegisterHotKey` (0% idle CPU, ~20 MB working set), records 16 kHz mono 24 kbps Opus via FFmpeg DirectShow (~30 KB per 10 seconds), and pastes via clipboard + Win32 `SendInput`.

## Prerequisites

- Windows 10/11 and Python 3.10+
- FFmpeg in `PATH` (`winget install Gyan.FFmpeg`)
- A Gemini API key (`GEMINI_API_KEY`)

## Setup

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git
cd fala-dictate
pip install -r requirements.txt
copy .env.example .env   # add GEMINI_API_KEY

python fala.py test      # 2-second mic + API check
python fala.py start     # background pythonw.exe daemon
```

## Commands

- `python fala.py start` / `stop` / `status` / `fg`
- `python fala.py test` — record 2s clip and print transcription latency
- `python fala.py mode casual` / `formal` — live switch between chat punctuation and formal punctuation
- `python fala.py autostart on` — register Windows Startup launcher

Audio cues: `880 Hz` start recording, `540 Hz` transcribing, `1046 Hz` pasted, low double beep on error (details in `fala.log`).

## Configuration (`.env`)

| Variable | Default | Notes |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *(required)* | Google AI Studio key |
| `FALA_LANGUAGE` | `auto` | `auto`, `en`, `pt-br`, etc. |
| `FALA_MODE` | `casual` | `casual` or `formal` |
| `FALA_HOTKEY` | `F8` | `F1`–`F24` or combos like `Alt+F8` |
| `FALA_MODEL` / `FALA_FALLBACK_MODEL` | `gemini-2.5-flash-lite` / `gemini-2.5-flash` | Primary + fallback |
| `FALA_MIC` | *(auto)* | Exact DirectShow name from `ffmpeg -list_devices true -f dshow -i dummy` |
| `FALA_CUSTOM_VOCAB` | *(empty)* | Comma-separated technical terms to preserve spelling |

## Caveats

- Windows UIPI prevents `SendInput` from pasting into elevated (Administrator) windows when `fala.py` runs unprivileged; the text remains in your clipboard for manual `Ctrl+V`.
- If `F8` is already bound by another app (debugger/recorder), change `FALA_HOTKEY` in `.env`.

## License

MIT — see [LICENSE](LICENSE).
