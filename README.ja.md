<p align="right">
  <a href="./README.md"><img src="./assets/flags/us.svg" width="16" align="absmiddle" alt="EN" /> EN</a>
  &nbsp;·&nbsp;
  <a href="./README.pt-BR.md"><img src="./assets/flags/br.svg" width="16" align="absmiddle" alt="PT-BR" /> PT-BR</a>
  &nbsp;·&nbsp;
  <img src="./assets/flags/jp.svg" width="16" align="absmiddle" alt="日本語" /> <strong>日本語</strong>
  &nbsp;·&nbsp;
  <a href="./README.zh-CN.md"><img src="./assets/flags/cn.svg" width="16" align="absmiddle" alt="中文" /> 中文</a>
</p>

# fala-dictate

**単一 Python ファイルで動く Windows グローバル音声入力 — 約 20 MB RAM、待機 CPU 0%、Electron 不使用。**

どの Windows アプリ上（VS Code、Discord、Slack、ブラウザ、ターミナル）でも **`F8`** を押して話し、もう一度 **`F8`** を押すだけで、Gemini Flash 経由の文字起こしが 1 秒以内にカーソル位置へ自動ペーストされます。

![fala-dictate preview](assets/preview.png)

---

## 特徴とベンチマーク

| 項目 | fala-dictate | 一般的な Electron 音声アプリ | ローカル Whisper GUI |
| :--- | :--- | :--- | :--- |
| **待機 RAM** | **約 18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **待機 CPU** | **0.0%** (Win32 `GetMessageW`) | 1–5% | 0–2% |
| **10秒音声サイズ** | **約 30 KB** (16 kHz Opus) | 160–320 KB | ローカルメモリ |
| **依存関係** | `httpx`, `pyperclip` + FFmpeg | Chromium + Node | PyTorch / CUDA |
| **モード切替** | `casual` / `formal` を再起動なしで切替 | 有料プラン | 生テキスト |

---

## クイックスタート (PowerShell)

必要環境: Windows 10/11、Python 3.10+、FFmpeg (`winget install Gyan.FFmpeg`)、[Google AI Studio](https://aistudio.google.com/apikey) の API キー。

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git; cd fala-dictate; pip install -r requirements.txt; Copy-Item .env.example .env; notepad .env
```

`.env` に `GEMINI_API_KEY`（任意で `FALA_LANGUAGE=ja` や `auto`）を設定して起動します:

```powershell
python fala.py test    # 2秒間のマイク＆API疎通テスト
python fala.py start   # バックグラウンド常駐起動（約 20 MB RAM）
```

## ライセンス

[MIT](LICENSE)
