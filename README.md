# NORA - Offline RAG Application

A fully offline multimodal Retrieval Augmented Generation system for Smart India Hackathon 2025.

## 📦 Download & Install

Download the installer for your platform from [Releases](../../releases):

| Platform | File | Size |
|----------|------|------|
| Windows | `NORA-Setup-1.0.0.exe` | ~100 MB |
| Linux | `NORA-1.0.0.AppImage` | ~100 MB |
| macOS | `NORA-1.0.0.dmg` | ~100 MB |

> **Note:** On first launch, NORA will download AI models (~575 MB) automatically.

## 🚀 Features

- **Smart Search**: Find documents by meaning, not just keywords
- **Image Search**: Search images using text or other images (CLIP)
- **Voice Search**: Speak your queries (Whisper)
- **Fully Offline**: All AI models run locally - no internet needed
- **Premium UI**: Modern dark theme with glassmorphism effects

## 🔧 Building from Source

### Prerequisites

- **Python 3.9+** with pip
- **Node.js 18+** with npm
- **Tesseract OCR** (optional, for image text extraction)

### Quick Build

**Windows:**
```batch
build-win.bat
```

**Linux/macOS:**
```bash
chmod +x build.sh
./build.sh
```

The installer will be created in `frontend/dist/`.

### Manual Build Steps

1. **Build Python Backend:**
   ```bash
   cd backend
   pip install pyinstaller
   pip install -r requirements.txt
   pyinstaller backend.spec --noconfirm
   ```

2. **Build Electron App:**
   ```bash
   cd frontend
   npm install
   npm run build        # Builds for current platform
   npm run build:win    # Windows only
   npm run build:linux  # Linux only
   npm run build:mac    # macOS only
   ```

## 🛠️ Development Setup

### 1. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
python main.py
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev   # Opens DevTools
```

## 📁 Project Structure

```
Nora-Rag/
├── backend/
│   ├── main.py              # FastAPI server
│   ├── backend.spec         # PyInstaller config
│   └── services/
│       ├── model_manager.py # First-run model downloads
│       ├── embedding.py     # Text embeddings
│       ├── multimodal.py    # CLIP + Whisper
│       └── search.py        # Vector search
└── frontend/
    ├── main.js              # Electron main process
    ├── package.json         # Build configuration
    └── renderer/
        ├── index.html       # Main UI
        ├── setup.html       # First-run wizard
        └── app.js           # App logic
```

## 🧠 Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | FastAPI + Python |
| Vector DB | ChromaDB |
| Text Embeddings | sentence-transformers (MiniLM) |
| Image Understanding | CLIP (OpenAI) |
| Voice Recognition | Whisper (OpenAI) |
| Frontend | Electron |
| Build | PyInstaller + electron-builder |

## 👥 Team

**MICRO SPARKS** - Smart India Hackathon 2025
