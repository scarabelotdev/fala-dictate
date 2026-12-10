<p align="right">
  <a href="./README.md"><img src="./assets/flags/us.svg" width="16" align="absmiddle" alt="EN" /> EN</a>
  &nbsp;·&nbsp;
  <img src="./assets/flags/br.svg" width="16" align="absmiddle" alt="PT-BR" /> <strong>PT-BR</strong>
  &nbsp;·&nbsp;
  <a href="./README.ja.md"><img src="./assets/flags/jp.svg" width="16" align="absmiddle" alt="日本語" /> 日本語</a>
  &nbsp;·&nbsp;
  <a href="./README.zh-CN.md"><img src="./assets/flags/cn.svg" width="16" align="absmiddle" alt="中文" /> 中文</a>
</p>

# fala-dictate

**Ditado global por voz no Windows em um único arquivo Python — ~20 MB de RAM, 0% de CPU ociosa, zero Electron.**

Aperte **`F8`** em qualquer app do Windows (VS Code, Discord, Slack, WhatsApp, navegador ou terminal), fale naturalmente, aperte **`F8`** novamente e o texto transcrito pelo Gemini Flash é colado direto no cursor em menos de 1 segundo.

![fala-dictate preview](assets/preview.png)

---

## Por que fala-dictate?

A maioria dos apps de ditado embarca um Electron/Chromium inteiro que fica ocioso em 300–650 MB de RAM. O **fala-dictate** usa Win32 `RegisterHotKey` nativo (0% CPU parado), grava Opus 24 kbps ultracompacto via FFmpeg, transcreve no Gemini Flash e cola via Win32 `SendInput`.

| Métrica | fala-dictate | Apps Electron Comuns | Whisper GUI Local |
| :--- | :--- | :--- | :--- |
| **RAM Ociosa** | **~18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **CPU Ociosa** | **0.0%** (`GetMessageW`) | 1–5% | 0–2% |
| **Áudio (10s)** | **~30 KB** (Opus 16 kHz mono) | 160–320 KB WAV | Buffer local |
| **Dependências** | `httpx`, `pyperclip` + FFmpeg | Chromium + Node | PyTorch / CUDA |
| **Estilos** | `casual` (DM) & `formal` (troca ao vivo) | Plano pago | Texto bruto |
| **Custo** | **BYOK** (centavos por hora) | US$ 10–15 / mês | Grátis (exige GPU) |

---

## Como Funciona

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

- **Feedback sonoro suave (Win32):** `880 Hz` gravando, `540 Hz` transcrevendo, `1046 Hz` colado no cursor, bip duplo baixo em erro (`fala.log`).

---

## Comandos CLI

| Comando | Descrição |
| :--- | :--- |
| `python fala.py start` | Inicia o daemon silencioso (`pythonw.exe`, ~20 MB RAM) |
| `python fala.py stop` | Encerra o daemon |
| `python fala.py status` | Mostra PID, RAM, hotkey, idioma e modo |
| `python fala.py test` | Grava 2 segundos e valida microfone + latência da API |
| `python fala.py mode casual` | Troca ao vivo para ritmo natural de chat/DM |
| `python fala.py mode formal` | Troca ao vivo para pontuação formal |
| `python fala.py autostart on` | Registra inicialização silenciosa com o Windows |

---

## Início Rápido

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git
cd fala-dictate
pip install -r requirements.txt
Copy-Item .env.example .env
# Adicione GEMINI_API_KEY no .env
python fala.py test
python fala.py start
```

---

## Configuração (`.env`)

| Variável | Padrão | Descrição |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *(obrigatório)* | Sua chave da API Google Gemini |
| `FALA_LANGUAGE` | `auto` | `auto`, `pt-br`, `en` ou qualquer código de idioma |
| `FALA_MODE` | `casual` | `casual` (chat/DM) ou `formal` (pontuação padrão) |
| `FALA_HOTKEY` | `F8` | Atalho global (`F1`–`F24`, `Alt+F8`, `Ctrl+Shift+Space`) |
| `FALA_MODEL` | `gemini-2.5-flash-lite` | Modelo primário de baixa latência |
| `FALA_FALLBACK_MODEL` | `gemini-2.5-flash` | Fallback automático se o primário falhar |
| `FALA_CUSTOM_VOCAB` | *(vazio)* | Termos técnicos separados por vírgula |

---

## Solução de Problemas

- **FFmpeg não encontrado:** Instale com `winget install Gyan.FFmpeg` e reabra o terminal.
- **Microfone errado:** Liste dispositivos com `ffmpeg -list_devices true -f dshow -i dummy` e defina `FALA_MIC`.
- **Janela como Administrador:** O UIPI do Windows impede colar automaticamente; o texto continua na área de transferência (`Ctrl+V`).

---

## Licença

Licença MIT — veja [LICENSE](LICENSE).
