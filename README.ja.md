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

**単一 Python ファイルの Windows グローバル音声入力 — RAM 約 20 MB・アイドル CPU 0%・Electron 不使用。**

VS Code・Discord・ブラウザなど任意のアプリで **`F8`** を押して話し、もう一度 **`F8`** を押すだけで Gemini Flash が 1 秒以内に文字起こししてカーソル位置へ貼り付けます。

![fala-dictate preview](assets/preview.png)

---

## なぜ fala-dictate なのか

従来の音声入力アプリは Electron だけで 300〜650 MB のメモリを消費します。**fala-dictate** は Win32 `RegisterHotKey`（アイドル CPU 0%）、FFmpeg 24 kbps Opus 録音、Win32 `SendInput` 貼り付けだけで超軽量動作を実現します。

| 指標 | fala-dictate | 一般的な Electron 音声入力 | ローカル Whisper GUI |
| :--- | :--- | :--- | :--- |
| **アイドル RAM** | **約 18〜25 MB** | 300〜650 MB | 800 MB〜3 GB+ |
| **アイドル CPU** | **0.0%**（`GetMessageW`） | 1〜5% | 0〜2% |
| **10 秒音声サイズ** | **約 30 KB**（Opus） | 160〜320 KB WAV | ローカルバッファ |
| **文体モード** | `casual` / `formal` 即時切替 | 有料プラン | 生テキスト |
| **コスト** | **BYOK**（数セント/時間） | 月額 $10〜15 | 無料（GPU 必要） |

---

## 動作フロー

```mermaid
flowchart LR
    A["F8 (Any App)"] --> B["Win32 RegisterHotKey"]
    B --> C["FFmpeg DirectShow\n16kHz Mono Opus (.ogg)"]
    C --> D["Press F8 Again"]
    D --> E["Gemini Flash API\n(Primary + Fallback)"]
    E --> F{"Mode?"}
    F -- "casual" --> G["DM Cleanup"]
    F -- "formal" --> H["Clean Punctuation"]
    G & H --> I["Clipboard + Win32 SendInput\n(Ctrl+V at Cursor)"]
```

- **ビープ音フィードバック:** `880 Hz` 録音開始、`540 Hz` 文字起こし中、`1046 Hz` 貼り付け完了。

---

## CLI コマンド

| コマンド | 説明 |
| :--- | :--- |
| `python fala.py start` | バックグラウンド常駐起動（`pythonw.exe`） |
| `python fala.py stop` | デーモン停止 |
| `python fala.py status` | PID・RAM・ホットキー・言語を表示 |
| `python fala.py test` | 2 秒録音でマイクと API 応答をテスト |
| `python fala.py mode casual` / `formal` | 再起動なしで文体切替 |
| `python fala.py autostart on` | Windows 自動起動登録 |

---

## クイックスタート

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git
cd fala-dictate
pip install -r requirements.txt
Copy-Item .env.example .env
python fala.py test
python fala.py start
```

---

## 設定（`.env`）

`GEMINI_API_KEY`・`FALA_LANGUAGE`（`auto` / `ja` / `en`）・`FALA_MODE`（`casual` / `formal`）・`FALA_HOTKEY`（既定 `F8`）・`FALA_CUSTOM_VOCAB` を自由に設定できます。

---

## トラブルシューティング

- **FFmpeg 未導入:** `winget install Gyan.FFmpeg` で導入してください。
- **管理者ウィンドウへの貼り付け:** クリップボードには保存されているため手動で `Ctrl+V` してください。

---

## ライセンス

MIT License — 詳細は [LICENSE](LICENSE) を参照してください。
