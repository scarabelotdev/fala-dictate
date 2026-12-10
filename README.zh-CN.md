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

**单文件 Python Windows 全局语音听写工具——仅占约 20 MB 内存、空闲 0% CPU、告别 Electron。**

在任意 Windows 应用（VS Code、Discord、微信、浏览器、终端）中按下 **`F8`** 说话，再按 **`F8`**，Gemini Flash 1 秒内完成转写并直接粘贴到光标处。

![fala-dictate preview](assets/preview.png)

---

## 为什么选择 fala-dictate？

市面常见语音输入软件动辄内置 Electron 吃掉 300–650 MB 内存。**fala-dictate** 采用原生 Win32 `RegisterHotKey` 阻塞消息循环（空闲 0% CPU）、FFmpeg 24 kbps Opus 压缩录音与 Win32 `SendInput` 粘贴。

| 指标 | fala-dictate | 常见 Electron 听写软件 | 本地 Whisper GUI |
| :--- | :--- | :--- | :--- |
| **空闲内存** | **~18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **空闲 CPU** | **0.0%**（`GetMessageW`） | 1–5% | 0–2% |
| **10 秒音频体积** | **~30 KB**（Opus） | 160–320 KB WAV | 本地缓冲 |
| **文本风格** | `casual` / `formal` 实时切换 | 付费功能 | 原始输出 |
| **费用** | **自带 Key**（每小时仅几分钱） | $10–$15 / 月 | 免费（需显存） |

---

## 工作流程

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

- **提示音反馈：** `880 Hz` 开始录音、`540 Hz` 转写中、`1046 Hz` 已粘贴。

---

## CLI 命令

| 命令 | 说明 |
| :--- | :--- |
| `python fala.py start` | 后台静默启动（`pythonw.exe`） |
| `python fala.py stop` | 停止后台进程 |
| `python fala.py status` | 查看 PID、内存、热键与语言 |
| `python fala.py test` | 2 秒自检麦克风与 API 延迟 |
| `python fala.py mode casual` / `formal` | 热切换聊天/正式标点风格 |
| `python fala.py autostart on` | 注册 Windows 开机静默自启 |

---

## 快速开始

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git
cd fala-dictate
pip install -r requirements.txt
Copy-Item .env.example .env
python fala.py test
python fala.py start
```

---

## 配置说明（`.env`）

支持配置 `GEMINI_API_KEY`、`FALA_LANGUAGE`（`auto` / `zh` / `en`）、`FALA_MODE`、`FALA_HOTKEY`（默认 `F8`）与专业词表 `FALA_CUSTOM_VOCAB`。

---

## 常见问题

- **未找到 FFmpeg：** 运行 `winget install Gyan.FFmpeg` 后重启终端。
- **管理员窗口未自动粘贴：** 受 Windows UIPI 限制，文本仍在剪贴板中，手动 `Ctrl+V` 即可。

---

## 许可证

MIT 协议 — 详见 [LICENSE](LICENSE)。
