# 🕵️ The Lost & Found Detective

A clean, self-contained Streamlit web application that helps users browse lost & found reports, submit new entries to a local JSON database (`items_db.json`), and cross-reference matching lost/found items using Google's official `google-genai` SDK (`google.genai`).

## Features

- **Browse & Filter Items**: Search across titles, descriptions, locations, and IDs with filters for `All / Lost / Found`, category, location, and date sorting.
- **AI Detective Match**: Compare any lost or found report (or a custom description) against opposite-status entries using Gemini (`gemini-2.5-flash`) with structured Pydantic outputs:
  - Ranked candidate matches with `0–100%` confidence scores and High/Medium/Low badges
  - Concise reasoning and extracted detective clues
  - Suggested ownership verification questions and next steps
  - **Graceful Fallback**: Automatically switches to an **Offline Heuristic Fallback** matcher if `GEMINI_API_KEY` is missing, invalid, or temporarily unreachable.
- **Report Lost / Found Item**: Validated submission form that generates sequential IDs (`LF-XXXX`) and persists directly to `items_db.json`.

## Project Structure

```text
.
├── .streamlit/
│   └── config.toml      # Dark-mode Streamlit theme settings
├── app.py               # Streamlit dashboard UI & custom CSS styling
├── agents.py            # Gemini AI detective matching + offline heuristic fallback
├── db.py                # Atomic JSON persistence & filtering helpers
├── items_db.json        # Pre-populated sample lost & found records
├── requirements.txt     # Minimal Python dependencies
├── .env.example         # Environment variable template
└── README.md            # Setup and usage instructions
```

## Setup & Installation

1. **Create and activate a virtual environment** (recommended):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**:

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key**:

   Copy `.env.example` to `.env` (if you don't already have `.env`) and set your key:

   ```env
   GEMINI_API_KEY=your_real_gemini_api_key
   ```

   > **Note:** Never commit `.env` to version control. If `GEMINI_API_KEY` is missing or invalid, the app displays a clear notice in the UI without exposing secrets and falls back to local heuristic matching.

## Running the App

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

(If your virtual environment is already activated, `streamlit run app.py` also works.)

Open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.
