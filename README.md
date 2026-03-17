# Search Memory

A native-feeling, fully searchable semantic memory for macOS. Unifies images, videos, audio, PDFs, and text documents into a single vector space using **Gemini Embedding 2**, stored in **ChromaDB**, and queryable via a **Raycast extension**.

## How It Works

```
New/modified file → File System Watcher
                        ↓
               Gemini API (describe/transcribe/embed)
                        ↓
                   ChromaDB (local)
                        ↓
           FastAPI Backend (127.0.0.1:8765)
                        ↓
              Raycast Extension (search UI)
```

Supported file types: `.pdf`, `.txt`, `.md`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.mp4`, `.mov`, `.m4a`, `.mp3`, `.wav`

## Prerequisites

- Python 3.11+
- Node.js 18+
- [Raycast](https://raycast.com) (for the search UI)
- A [Google AI Studio API key](https://aistudio.google.com/app/apikey) (free tier works)

## Setup

### 1. Clone and configure

```bash
git clone https://github.com/ishaanjoshi/search_for_anything
cd search_for_anything
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=your_key_here
```

### 2. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Start the backend

```bash
cd backend
uvicorn main:app --host 127.0.0.1 --port 8765
# or from the repo root:
bash launch.sh
```

Verify it's running:
```bash
curl http://127.0.0.1:8765/health
# → {"status":"ok","chroma":"connected"}
```

### 4. Run the backfill (optional, for existing files)

```bash
# Preview what would be embedded (no API calls)
python scripts/backfill.py --dry-run

# Embed your Downloads and Documents
python scripts/backfill.py --dirs ~/Downloads --dirs ~/Documents

# Limit to first 50 files for testing
python scripts/backfill.py --dirs ~/Downloads --limit 50
```

### 5. Install the Raycast extension

```bash
cd raycast-extension
npm install
npm run dev   # Opens Raycast in developer mode
```

Then in Raycast, search for **"Search Memory"**.

## Auto-Start on Login (optional)

Edit `com.searchmemory.backend.plist` — replace `/path/to/...` with absolute paths:
- Python executable (`which python3`)
- Backend directory
- `.env` file location
- Your username in the log paths

Then install:
```bash
cp com.searchmemory.backend.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.searchmemory.backend.plist
```

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/search?q=query&limit=10` | Semantic search |
| `POST` | `/ingest` | Embed a file `{"file_path": "/abs/path"}` |
| `DELETE` | `/memory/{id}` | Remove a memory by ID |
| `GET` | `/health` | Health check |
| `GET` | `/stats` | Total count + breakdown by file type |

## Storage

All data is stored locally:
- `~/.search_memory/chroma/` — ChromaDB vector database
- `~/.search_memory/thumbnails/` — Generated thumbnails
- `~/.search_memory/logs/` — Server logs (if using launchd)

## Privacy

- All vectors and metadata are stored locally on your machine
- File content is only sent to the Gemini API for embedding generation (images, video, audio)
- API key is stored in your local `.env` file only
- The API server is bound to `127.0.0.1` and is not accessible from other machines
