#!/usr/bin/env python3
"""fala-dictate — Lightweight global voice dictation for Windows.

Press a global hotkey (default: F8) in any Windows app to record microphone audio
via FFmpeg, transcribe it with Gemini Flash, and paste the result directly at your
cursor via Win32 SendInput (Ctrl+V).

Zero Electron, zero background CPU (event-driven Win32 RegisterHotKey), ~20 MB RAM.
"""

from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import winsound
from datetime import datetime
from pathlib import Path

import httpx
import pyperclip

BASE_DIR = Path(__file__).resolve().parent
PID_FILE = BASE_DIR / "fala.pid"
LOG_FILE = BASE_DIR / "fala.log"
ENV_FILE = BASE_DIR / ".env"
MODE_FILE = BASE_DIR / "mode.txt"

DEFAULT_MODEL = "gemini-2.5-flash-lite"
DEFAULT_FALLBACK_MODEL = "gemini-2.5-flash"
DEFAULT_LANGUAGE = "auto"
DEFAULT_MODE = "casual"
DEFAULT_HOTKEY = "F8"
DEFAULT_MAX_RECORD_SECONDS = 120

DEFAULT_TECH_VOCAB = [
    "API",
    "CLI",
    "Discord",
    "Docker",
    "Gemini",
    "Git",
    "GitHub",
    "JSON",
    "Kubernetes",
    "LLM",
    "PowerShell",
    "Python",
    "Slack",
    "TypeScript",
    "VS Code",
    "WhatsApp",
]

# Win32 constants
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
HOTKEY_ID = 1

VK_CONTROL = 0x11
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002
INPUT_KEYBOARD = 1

CREATE_NO_WINDOW = 0x08000000
MUTEX_NAME = "Global\\FalaDictateSingleInstance"

MODIFIER_MAP: dict[str, int] = {
    "ALT": MOD_ALT,
    "CTRL": MOD_CONTROL,
    "CONTROL": MOD_CONTROL,
    "SHIFT": MOD_SHIFT,
    "WIN": MOD_WIN,
    "SUPER": MOD_WIN,
    "META": MOD_WIN,
}

VK_MAP: dict[str, int] = {
    **{f"F{i}": 0x6F + i for i in range(1, 25)},  # F1 (0x70) .. F24 (0x87)
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{chr(c): c for c in range(ord("0"), ord("9") + 1)},
    **{f"NUMPAD{i}": 0x60 + i for i in range(10)},
    "SPACE": 0x20,
    "TAB": 0x09,
    "ENTER": 0x0D,
    "RETURN": 0x0D,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "BACKSPACE": 0x08,
    "INSERT": 0x2D,
    "INS": 0x2D,
    "DELETE": 0x2E,
    "DEL": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PGUP": 0x21,
    "PAGEDOWN": 0x22,
    "PGDN": 0x22,
    "PAUSE": 0x13,
    "CAPSLOCK": 0x14,
    "SCROLLLOCK": 0x91,
    "PRINTSCREEN": 0x2C,
    "BACKTICK": 0xC0,
    "TILDE": 0xC0,
    "`": 0xC0,
}


def load_env() -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing vars."""
    if not ENV_FILE.exists():
        return
    for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def get_api_key() -> str:
    return (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("FALA_GEMINI_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or ""
    ).strip()


def get_language() -> str:
    return (os.environ.get("FALA_LANGUAGE") or DEFAULT_LANGUAGE).strip().lower() or DEFAULT_LANGUAGE


def get_mode() -> str:
    if MODE_FILE.exists():
        m = MODE_FILE.read_text(encoding="utf-8").strip().lower()
        if m in ("casual", "formal"):
            return m
    env_mode = (os.environ.get("FALA_MODE") or DEFAULT_MODE).strip().lower()
    return env_mode if env_mode in ("casual", "formal") else DEFAULT_MODE


def get_custom_vocab() -> list[str]:
    raw = os.environ.get("FALA_CUSTOM_VOCAB", "").strip()
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def get_max_record_seconds() -> int:
    raw = os.environ.get("FALA_MAX_SECONDS", "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return DEFAULT_MAX_RECORD_SECONDS


def parse_hotkey(spec: str | None = None) -> tuple[int, int, str]:
    """Parse a hotkey string (e.g. 'F8', 'Ctrl+Shift+Space', 'Alt+F9') into (modifiers, vk, label)."""
    raw = (spec if spec is not None else os.environ.get("FALA_HOTKEY", DEFAULT_HOTKEY)).strip()
    if not raw:
        raw = DEFAULT_HOTKEY

    parts = [p.strip().upper() for p in raw.split("+") if p.strip()]
    modifiers = MOD_NOREPEAT
    vk: int | None = None

    for idx, token in enumerate(parts):
        is_last = idx == len(parts) - 1
        if not is_last and token in MODIFIER_MAP:
            modifiers |= MODIFIER_MAP[token]
        elif is_last:
            if token in VK_MAP:
                vk = VK_MAP[token]
            elif token.startswith("0X"):
                try:
                    vk = int(token, 16)
                except ValueError:
                    vk = None
        else:
            vk = None
            break

    if vk is None:
        log(f"WARNING: Invalid FALA_HOTKEY '{raw}'. Falling back to {DEFAULT_HOTKEY}.")
        return MOD_NOREPEAT, VK_MAP[DEFAULT_HOTKEY], DEFAULT_HOTKEY

    return modifiers, vk, raw


def build_prompt(language: str, mode: str, custom_vocab: list[str]) -> str:
    vocab_items = list(dict.fromkeys([*DEFAULT_TECH_VOCAB, *custom_vocab]))
    vocab_str = ", ".join(vocab_items)

    if language == "pt-br":
        if mode == "formal":
            return (
                "Transcreva exatamente o que foi falado neste áudio em português do Brasil com pontuação limpa e correta.\n"
                "- Não invente palavras, não resuma e não adicione comentários.\n"
                f"- Corrija a grafia de termos técnicos ou nomes próprios quando claramente falados (ex: {vocab_str}).\n"
                "- Se não houver fala humana audível (apenas ruído de ambiente ou cliques), responda exatamente: EMPTY\n"
                "- Retorne APENAS o texto transcrito puro, sem aspas nem prefixos."
            )
        return (
            "Transcreva exatamente o que foi falado neste áudio em português do Brasil, no estilo natural de chat/DM.\n"
            "Regras de estilo (obrigatórias):\n"
            "- NÃO invente, NÃO resuma e NÃO mude as palavras faladas — escreva no ritmo natural de mensagem.\n"
            "- NUNCA coloque ponto final (.) no final da mensagem.\n"
            "- Evite ponto final no meio também quando uma vírgula leve ou quebra natural resolver.\n"
            "- Mantenha '?' em perguntas e '!' apenas quando houver ênfase clara.\n"
            "- Preserve contrações naturais exatamente como faladas: 'tá', 'to', 'pra', 'pro', 'né', 'aí', 'daí', 'tu', 'mano', 'cara', 'opa', 'beleza' (NÃO formalizar para 'está', 'estou', 'para', 'não é').\n"
            "- Em mensagens curtas de chat, pode começar com letra minúscula naturalmente.\n"
            "- Nunca use travessão (—), ponto-e-vírgula (;) ou formatação Markdown.\n"
            f"- Corrija apenas a grafia de termos técnicos ou nomes próprios quando claramente falados (ex: {vocab_str}).\n"
            "- Se não houver fala humana audível (apenas ruído de ambiente ou cliques), responda exatamente: EMPTY\n"
            "- Retorne APENAS o texto transcrito puro, sem aspas nem prefixos."
        )

    if language == "en":
        lang_clause = "in English"
    elif language == "auto":
        lang_clause = "in the exact language spoken (auto-detect, preserving natural code-switching if present)"
    else:
        lang_clause = f"in '{language}'"

    if mode == "formal":
        return (
            f"Transcribe verbatim what was spoken in this audio {lang_clause}, with clean, accurate punctuation and capitalization.\n"
            "- Do NOT invent words, summarize, translate, or add commentary.\n"
            f"- Fix spelling of clearly spoken technical terms or proper nouns (e.g., {vocab_str}).\n"
            "- If there is no audible human speech (only background noise or key clicks), reply exactly: EMPTY\n"
            "- Return ONLY the raw transcribed text, with no quotes or prefixes."
        )

    return (
        f"Transcribe verbatim what was spoken in this audio {lang_clause}, in a natural chat/DM style.\n"
        "Style rules (strict):\n"
        "- Do NOT invent, summarize, translate, or rewrite the speaker's words — match their natural conversational rhythm.\n"
        "- NEVER put a trailing period (.) at the very end of the message.\n"
        "- Keep '?' for questions and '!' only when there is clear emphasis.\n"
        "- Preserve natural spoken contractions and casual phrasing as spoken (do not over-formalize).\n"
        "- Never use em-dashes (—), semicolons (;), or Markdown formatting.\n"
        f"- Fix spelling of clearly spoken technical terms or proper nouns (e.g., {vocab_str}).\n"
        "- If there is no audible human speech (only background noise or key clicks), reply exactly: EMPTY\n"
        "- Return ONLY the raw transcribed text, with no quotes or prefixes."
    )


def postprocess_casual(text: str) -> str:
    text = text.replace(" — ", ", ").replace("—", ", ").replace(";", ",")
    text = re.sub(r"(?<!\.)\.$", "", text.strip())
    return text.strip()


def build_generation_config(model: str) -> dict[str, object]:
    cfg: dict[str, object] = {"temperature": 0.0}
    lower = model.lower()
    if lower.startswith("gemini-3"):
        cfg["thinkingConfig"] = {"thinkingLevel": "MINIMAL"}
    elif lower.startswith("gemini-2.5"):
        cfg["thinkingConfig"] = {"thinkingBudget": 0}
    return cfg


def log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    if sys.stdout and hasattr(sys.stdout, "isatty") and sys.stdout.isatty():
        print(line, flush=True)


def beep_async(tones: list[tuple[int, int]]) -> None:
    def _run() -> None:
        for freq, dur in tones:
            try:
                winsound.Beep(freq, dur)
            except Exception:
                pass

    threading.Thread(target=_run, daemon=True).start()


def detect_microphone() -> str:
    override = os.environ.get("FALA_MIC", "").strip()
    if override:
        return override
    try:
        proc = subprocess.run(
            ["ffmpeg", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=CREATE_NO_WINDOW,
            timeout=6,
        )
        # FFmpeg prints DirectShow device lists to stderr
        stderr = proc.stderr or ""
        for line in stderr.splitlines():
            m = re.search(r'"([^"]+)"\s*\(audio\)', line)
            if m:
                return m.group(1)

        # Fallback for older FFmpeg builds that group devices under "DirectShow audio devices"
        in_audio = False
        for line in stderr.splitlines():
            if "DirectShow audio devices" in line:
                in_audio = True
                continue
            if "DirectShow video devices" in line:
                in_audio = False
                continue
            if in_audio and "Alternative name" not in line:
                m = re.search(r'"([^"]+)"', line)
                if m:
                    return m.group(1)
    except FileNotFoundError:
        log("ERROR: FFmpeg not found in PATH. Install FFmpeg and restart.")
    except Exception as exc:
        log(f"ERROR detecting microphone: {exc}")
    return ""


# --- Win32 SendInput for reliable Ctrl+V in any focused window ---
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]


def send_ctrl_v() -> None:
    user32 = ctypes.windll.user32
    # Brief delay in case the user hasn't fully released the hotkey yet
    time.sleep(0.08)
    seq = [
        (VK_CONTROL, 0),
        (VK_V, 0),
        (VK_V, KEYEVENTF_KEYUP),
        (VK_CONTROL, KEYEVENTF_KEYUP),
    ]
    arr = (INPUT * len(seq))()
    for i, (vk, flags) in enumerate(seq):
        arr[i].type = INPUT_KEYBOARD
        arr[i].union.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0)
    user32.SendInput(len(seq), ctypes.byref(arr), ctypes.sizeof(INPUT))


def transcribe_ogg(audio_path: Path, api_key: str) -> str:
    raw = audio_path.read_bytes()
    if len(raw) < 600:
        return ""
    b64 = base64.b64encode(raw).decode("ascii")
    language = get_language()
    mode = get_mode()
    prompt = build_prompt(language, mode, get_custom_vocab())

    primary = os.environ.get("FALA_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    fallback = os.environ.get("FALA_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()
    models_to_try = [primary]
    if fallback and fallback not in models_to_try:
        models_to_try.append(fallback)

    last_err = ""
    for model in models_to_try:
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "audio/ogg", "data": b64}},
                    ]
                }
            ],
            "generationConfig": build_generation_config(model),
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            r = httpx.post(url, json=payload, timeout=25.0)
            if r.status_code != 200:
                last_err = f"{model} HTTP {r.status_code}: {r.text[:160]}"
                continue
            data = r.json()
            cands = data.get("candidates") or []
            if not cands:
                return ""
            parts = (cands[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            if not text or text.upper() in ("EMPTY", "VAZIO"):
                return ""
            if mode == "casual":
                text = postprocess_casual(text)
            return text
        except Exception as exc:
            last_err = f"{model}: {exc}"
            continue

    raise RuntimeError(last_err or "Transcription failed")


class DictationController:
    def __init__(self, api_key: str, mic_name: str, max_seconds: int) -> None:
        self.api_key = api_key
        self.mic_name = mic_name
        self.max_seconds = max_seconds
        self.lock = threading.Lock()
        self.proc: subprocess.Popen[bytes] | None = None
        self.audio_path: Path | None = None
        self.started_at: float = 0.0
        self.busy_transcribing: bool = False
        self.watchdog_timer: threading.Timer | None = None

    def toggle(self) -> None:
        with self.lock:
            if self.busy_transcribing:
                log("Still transcribing previous clip — please wait a second.")
                return
            if self.proc is None:
                self._start_locked()
            else:
                self._stop_and_transcribe_locked()

    def _start_locked(self) -> None:
        tmp = Path(tempfile.gettempdir()) / f"fala_{int(time.time() * 1000)}.ogg"
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "dshow",
            "-i",
            f"audio={self.mic_name}",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "libopus",
            "-b:a",
            "24k",
            str(tmp),
            "-loglevel",
            "error",
        ]
        try:
            self.proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                creationflags=CREATE_NO_WINDOW,
            )
            self.audio_path = tmp
            self.started_at = time.time()
            beep_async([(880, 65)])
            log(f"Recording... (mic: {self.mic_name})")
            self.watchdog_timer = threading.Timer(self.max_seconds, self._auto_stop)
            self.watchdog_timer.daemon = True
            self.watchdog_timer.start()
        except Exception as exc:
            self.proc = None
            self.audio_path = None
            beep_async([(260, 140), (220, 140)])
            log(f"ERROR starting recording: {exc}")

    def _auto_stop(self) -> None:
        with self.lock:
            if self.proc is not None:
                log(f"Max recording time ({self.max_seconds}s) reached — stopping automatically.")
                self._stop_and_transcribe_locked()

    def _stop_and_transcribe_locked(self) -> None:
        if self.watchdog_timer:
            self.watchdog_timer.cancel()
            self.watchdog_timer = None

        proc = self.proc
        audio_path = self.audio_path
        dur = time.time() - self.started_at
        self.proc = None
        self.audio_path = None
        self.busy_transcribing = True

        beep_async([(540, 65)])
        threading.Thread(
            target=self._finish_worker,
            args=(proc, audio_path, dur),
            daemon=True,
        ).start()

    def _finish_worker(
        self,
        proc: subprocess.Popen[bytes] | None,
        audio_path: Path | None,
        dur: float,
    ) -> None:
        try:
            if proc is not None:
                try:
                    if proc.stdin:
                        proc.stdin.write(b"q\n")
                        proc.stdin.flush()
                    proc.wait(timeout=4.0)
                except Exception:
                    try:
                        proc.terminate()
                        proc.wait(timeout=2.0)
                    except Exception:
                        proc.kill()

            if not audio_path or not audio_path.exists():
                log("Audio file was not created (check microphone name or FFmpeg).")
                beep_async([(280, 120)])
                return

            if dur < 0.35:
                log("Recording too short (<0.35s) — ignored.")
                beep_async([(340, 80)])
                return

            t0 = time.time()
            text = transcribe_ogg(audio_path, self.api_key)
            lat = time.time() - t0
            if not text:
                log(f"No audible speech ({dur:.1f}s audio, {lat:.2f}s API).")
                beep_async([(340, 90)])
                return

            pyperclip.copy(text)
            send_ctrl_v()
            beep_async([(1046, 55)])
            preview = text if len(text) <= 90 else text[:90] + "..."
            log(f"OK ({dur:.1f}s speech -> {lat:.2f}s STT): {preview}")
        except Exception as exc:
            beep_async([(260, 130), (220, 130)])
            log(f"Transcription error: {exc}")
        finally:
            if audio_path and audio_path.exists():
                try:
                    audio_path.unlink()
                except Exception:
                    pass
            with self.lock:
                self.busy_transcribing = False


def is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return code.value == 259  # STILL_ACTIVE
        return False
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def read_pid() -> int | None:
    if not PID_FILE.exists():
        return None
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        return pid if is_pid_running(pid) else None
    except Exception:
        return None


def get_ram_mb(pid: int) -> float | None:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {pid}).WorkingSet64"],
            text=True,
            creationflags=CREATE_NO_WINDOW,
            timeout=4,
        ).strip()
        return int(out) / (1024 * 1024)
    except Exception:
        return None


def run_daemon_loop() -> int:
    load_env()
    api_key = get_api_key()
    if not api_key:
        log("ERROR: GEMINI_API_KEY not found in environment or .env")
        return 1

    mic = detect_microphone()
    if not mic:
        log("ERROR: No DirectShow audio input detected. Set FALA_MIC in .env or check FFmpeg.")
        return 1

    # Prevent duplicate instances via Win32 named mutex
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        log("fala-dictate is already running in another instance.")
        return 0

    modifiers, vk, hotkey_label = parse_hotkey()
    user32 = ctypes.windll.user32
    if not user32.RegisterHotKey(None, HOTKEY_ID, modifiers, vk):
        log(f"ERROR: Could not register global hotkey '{hotkey_label}' (it may already be in use).")
        if mutex:
            ctypes.windll.kernel32.CloseHandle(mutex)
        return 1

    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    model = os.environ.get("FALA_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    ctrl = DictationController(api_key=api_key, mic_name=mic, max_seconds=get_max_record_seconds())
    log(
        f"fala-dictate ONLINE (PID {os.getpid()}) | Hotkey: {hotkey_label} | "
        f"Lang: {get_language()} | Mode: {get_mode()} | Mic: {mic} | Model: {model}"
    )

    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                ctrl.toggle()
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except KeyboardInterrupt:
        pass
    finally:
        user32.UnregisterHotKey(None, HOTKEY_ID)
        try:
            if PID_FILE.exists() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except Exception:
            pass
        if mutex:
            ctypes.windll.kernel32.CloseHandle(mutex)
        log("fala-dictate stopped.")
    return 0


def cmd_start() -> int:
    load_env()
    _, _, hotkey_label = parse_hotkey()
    existing = read_pid()
    if existing:
        ram = get_ram_mb(existing)
        ram_s = f" ({ram:.1f} MB RAM)" if ram else ""
        print(f"fala-dictate is already running (PID {existing}){ram_s}. Press {hotkey_label} in any window to dictate.")
        return 0

    python_exe = Path(sys.executable)
    pythonw = python_exe.with_name("pythonw.exe")
    exe = str(pythonw if pythonw.exists() else python_exe)
    subprocess.Popen(
        [exe, str(Path(__file__).resolve()), "_daemon"],
        cwd=str(BASE_DIR),
        creationflags=CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
        close_fds=True,
    )
    for _ in range(25):
        time.sleep(0.15)
        pid = read_pid()
        if pid:
            ram = get_ram_mb(pid)
            ram_s = f" | RAM: {ram:.1f} MB" if ram else ""
            print(
                f"fala-dictate ONLINE (PID {pid}{ram_s}) — press {hotkey_label} in any app to record, "
                f"and {hotkey_label} again to paste."
            )
            return 0
    print(f"Warning: Timed out waiting for daemon startup. Check {LOG_FILE}")
    return 1


def cmd_stop() -> int:
    pid = read_pid()
    if not pid:
        print("fala-dictate is not running.")
        return 0
    subprocess.run(
        ["taskkill", "/PID", str(pid), "/F"],
        capture_output=True,
        creationflags=CREATE_NO_WINDOW,
    )
    if PID_FILE.exists():
        try:
            PID_FILE.unlink()
        except Exception:
            pass
    print(f"fala-dictate stopped (PID {pid}).")
    return 0


def cmd_status() -> int:
    load_env()
    _, _, hotkey_label = parse_hotkey()
    pid = read_pid()
    if not pid:
        print("fala-dictate: STOPPED (run `python fala.py start` to launch).")
        return 0
    ram = get_ram_mb(pid)
    ram_s = f"{ram:.1f} MB" if ram else "?"
    print(
        f"fala-dictate: ONLINE | PID {pid} | RAM: {ram_s} | Hotkey: {hotkey_label} | "
        f"Lang: {get_language()} | Mode: {get_mode()} | Log: {LOG_FILE}"
    )
    return 0


def cmd_test() -> int:
    load_env()
    api_key = get_api_key()
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found in environment or .env.")
        return 1
    mic = detect_microphone()
    if not mic:
        print("ERROR: No microphone detected via FFmpeg DirectShow. Set FALA_MIC in .env.")
        return 1
    tmp = Path(tempfile.gettempdir()) / "fala_selftest.ogg"
    print(f"Recording 2s self-test from mic '{mic}'...")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "dshow",
            "-i",
            f"audio={mic}",
            "-t",
            "2",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "libopus",
            "-b:a",
            "24k",
            str(tmp),
            "-loglevel",
            "error",
        ],
        capture_output=True,
        text=True,
        creationflags=CREATE_NO_WINDOW,
    )
    if proc.returncode != 0 or not tmp.exists():
        print("ERROR recording audio:", proc.stderr)
        return 1
    size_kb = tmp.stat().st_size / 1024
    model = os.environ.get("FALA_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    print(f"Recorded {size_kb:.1f} KB. Sending to {model}...")
    t0 = time.time()
    text = transcribe_ogg(tmp, api_key)
    lat = time.time() - t0
    tmp.unlink(missing_ok=True)
    if text:
        print(f"Transcribed in {lat:.2f}s: {text!r}")
    else:
        print(f"API responded 200 OK in {lat:.2f}s (no audible speech in 2s clip — expected if silent).")
    return 0


def cmd_autostart(enable: bool) -> int:
    startup = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    vbs = startup / "fala_dictate.vbs"
    if not enable:
        if vbs.exists():
            vbs.unlink()
            print("Windows Startup autostart removed.")
        else:
            print("Windows Startup autostart was already disabled.")
        return 0
    python_exe = Path(sys.executable)
    pythonw = python_exe.with_name("pythonw.exe")
    exe = str(pythonw if pythonw.exists() else python_exe)
    script = str(Path(__file__).resolve())
    vbs.write_text(
        f'Set sh = CreateObject("WScript.Shell")\r\n'
        f'sh.Run """{exe}"" ""{script}"" _daemon", 0, False\r\n',
        encoding="utf-8",
    )
    print(f"Windows Startup autostart enabled: {vbs}")
    return 0


def print_usage() -> None:
    print(
        "Usage: python fala.py <command>\n"
        "\n"
        "Commands:\n"
        "  start                 Start background daemon (default if no command given)\n"
        "  stop                  Stop running background daemon\n"
        "  status                Show daemon status, PID, RAM usage, hotkey, and mode\n"
        "  test                  Record a 2-second test clip and verify Gemini API transcription\n"
        "  mode [casual|formal]  Show or switch dictation style live (no restart needed)\n"
        "  fg                    Run daemon in the foreground with live console logs\n"
        "  autostart [on|off]    Enable or disable automatic launch on Windows login\n"
        "  help                  Show this help message"
    )


def main() -> int:
    load_env()
    arg = (sys.argv[1].lower() if len(sys.argv) > 1 else "start").strip()
    if arg == "_daemon":
        return run_daemon_loop()
    if arg in ("start", "on"):
        return cmd_start()
    if arg in ("fg", "foreground"):
        return run_daemon_loop()
    if arg in ("stop", "off", "kill"):
        return cmd_stop()
    if arg == "status":
        return cmd_status()
    if arg == "test":
        return cmd_test()
    if arg == "mode":
        sub = (sys.argv[2].lower() if len(sys.argv) > 2 else "").strip()
        if sub in ("casual", "formal"):
            MODE_FILE.write_text(sub, encoding="utf-8")
            _, _, hotkey_label = parse_hotkey()
            print(f"Mode switched to: {sub} (applies immediately on next {hotkey_label}, no restart needed).")
        else:
            print(f"Current mode: {get_mode()} | Usage: python fala.py mode casual | formal")
        return 0
    if arg == "autostart":
        sub = (sys.argv[2].lower() if len(sys.argv) > 2 else "on").strip()
        return cmd_autostart(sub in ("on", "1", "true", "enable"))
    if arg in ("help", "-h", "--help"):
        print_usage()
        return 0
    print_usage()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
