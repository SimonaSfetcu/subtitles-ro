# Subtitles-RO

**Generate Romanian subtitles from any video file or internet link — runs 100% on your machine.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/license-MIT-22c55e)
![Offline](https://img.shields.io/badge/runs-100%25%20offline-7c6af7)

No API keys. No cloud uploads. No subscription. Drop in a file or paste a link and get a `.srt` in Romanian in minutes.

---

## Features

- **Fully local** — audio never leaves your machine; transcription is done by [whisper.cpp](https://github.com/ggerganov/whisper.cpp) running on your CPU
- **Any source** — drag-and-drop local video files (MP4, MKV, AVI, MOV, WEBM…) or paste a YouTube / web URL
- **Clean UI** — dark-themed interface, live progress log, runs in your browser at localhost
- **Standard output** — `.srt` files compatible with VLC, Premiere, HandBrake, and any subtitle editor
- **Cross-platform** — Windows, Linux, and macOS

---

## Screenshot

<!-- Add a screenshot or screen recording of the app here -->
> *Coming soon*

---

## Quick start

### 1. Prerequisites

| Tool | Platforms | How to get it |
|------|-----------|--------------|
| Python 3.10+ | all | [python.org](https://python.org) |
| ffmpeg | all | `sudo apt install ffmpeg` · `brew install ffmpeg` · [ffmpeg.org](https://ffmpeg.org/download.html) |
| cmake + C++ compiler | Linux / macOS only | `sudo apt install build-essential cmake` · `xcode-select --install && brew install cmake` |

> **Windows users** do not need cmake or a compiler — `setup.bat` downloads a pre-built whisper.cpp binary automatically.

### 2. Set up

**Windows**
```bat
setup.bat
```

**Linux / macOS**
```bash
bash setup.sh
```

The setup script handles everything: installs Python dependencies, downloads the whisper.cpp binary (Windows) or builds it from source (Linux/macOS), and downloads the `ggml-base` model (~142 MB).

### 3. Run

```bash
python app.py
```

A browser window opens automatically at `http://127.0.0.1:5757`.

---

## How it works

```
Input (local file or URL)
        │
        ├─ URL ────► yt-dlp downloads video / audio
        └─ File ───► ffmpeg re-encodes to MP4
              │
              ▼
      ffmpeg extracts 16 kHz mono WAV
              │
              ▼
      whisper.cpp transcribes → English SRT
              │
              ▼
      Google Translate (free endpoint) → Romanian SRT
              │
              ▼
      Download .srt  ·  preview in browser
```

Transcription runs locally via whisper.cpp — a fast C++ port of OpenAI's Whisper model. Translation uses Google's public endpoint with no API key required.

---

## Models

The setup script downloads `ggml-base` by default (~142 MB, good balance of speed and accuracy). You can swap to a larger model for better results:

```bash
# Linux / macOS — run from inside whisper.cpp/ after setup
bash models/download-ggml-model.sh small    # ~466 MB
bash models/download-ggml-model.sh medium   # ~1.5 GB
```

Then copy the `.bin` file into the `models/` folder.

---

## Project structure

```
subtitles-ro/
├── app.py                  Flask app, SSE job runner, routes
├── requirements.txt
├── setup.bat               Windows setup (downloads pre-built binary + model)
├── setup.sh                Linux/macOS setup (builds whisper.cpp + downloads model)
│
├── core/
│   ├── utils.py            Binary detection, shared logger, helpers
│   ├── downloader.py       yt-dlp wrapper (video + audio fallback)
│   ├── transcribe.py       ffmpeg + whisper.cpp pipeline
│   └── translate.py        SRT parser + Google Translate
│
├── ui/
│   ├── templates/index.html
│   └── static/
│       ├── css/style.css
│       └── js/main.js
│
├── whisper.cpp/            Populated by setup script (binary on Windows, built on Linux/macOS)
└── models/                 Place .bin model files here
```

---

## License

[MIT](LICENSE)
