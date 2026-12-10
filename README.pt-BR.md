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

**Ditado global por voz para Windows em um único arquivo Python — ~20 MB de RAM, 0% de CPU ociosa, zero Electron.**

Aperte **`F8`** em qualquer janela do Windows (VS Code, Discord, Slack, WhatsApp, navegadores, terminais), fale naturalmente, aperte **`F8`** de novo e a transcrição é colada direto no cursor em menos de 1 segundo via Gemini Flash.

![fala-dictate preview](assets/preview.png)

---

## Por que `fala-dictate`?

A maioria dos apps modernos de ditado empacota um Chromium/Electron inteiro consumindo 300–600 MB de RAM em repouso. O **`fala-dictate`** usa `RegisterHotKey` nativo do Win32 (loop bloqueante, 0% de CPU ociosa), grava áudio Opus supercompacto (24 kbps) via FFmpeg, transcreve com Gemini Flash e cola no cursor via Win32 `SendInput`.

| Métrica | fala-dictate | Apps Electron Típicos | Whisper Local GUI |
| :--- | :--- | :--- | :--- |
| **RAM Ociosa** | **~18–25 MB** | 300–650 MB | 800 MB – 3+ GB |
| **CPU Ociosa** | **0.0%** (Win32 `GetMessageW`) | 1–5% | 0–2% |
| **Payload de Áudio (10s)** | **~30 KB** (Opus 16 kHz mono) | 160–320 KB | Buffer local |
| **Dependências** | 2 pacotes pip (`httpx`, `pyperclip`) + FFmpeg | Chromium + Node | PyTorch / CUDA |
| **Estilos** | `casual` (chat/DM) e `formal` (troca ao vivo) | Plano pago | ASR bruto |
| **Custo** | **BYOK** (Gemini Flash-Lite — centavos/hora) | US$ 10–15/mês | Grátis (exige GPU/RAM) |

---

## Arquitetura

```mermaid
flowchart LR
    A["F8 (Qualquer App)"] --> B["Win32 RegisterHotKey"]
    B --> C["FFmpeg DirectShow
Opus 16kHz Mono (.ogg)"]
    C --> D["F8 Novamente"]
    D --> E["Gemini Flash API
(Primário + Fallback)"]
    E --> F{"Modo?"}
    F -- "casual" --> G["Estilo Natural Chat/DM"]
    F -- "formal" --> H["Pontuação Padrão"]
    G --> I["Clipboard + Win32 SendInput
(Ctrl+V no Cursor)"]
    H --> I
```

---

## Início Rápido (1 Comando — PowerShell)

Pré-requisitos: Windows 10/11, Python 3.10+, FFmpeg (`winget install Gyan.FFmpeg`) e uma chave da [Google AI Studio](https://aistudio.google.com/apikey).

```powershell
git clone https://github.com/scarabelotdev/fala-dictate.git; cd fala-dictate; pip install -r requirements.txt; Copy-Item .env.example .env; notepad .env
```

Adicione `GEMINI_API_KEY` (e opcionalmente `FALA_LANGUAGE=pt-br`) no `.env` e rode:

```powershell
python fala.py test    # Testa microfone + API Gemini em 2 segundos
python fala.py start   # Sobe o daemon silencioso em background (~20 MB RAM)
```

### Comandos CLI
`start` · `stop` · `status` · `test` · `mode casual` · `mode formal` · `fg` · `autostart on` · `.\install_autostart.ps1`

## Licença

[MIT](LICENSE)
