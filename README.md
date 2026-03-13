# 🌐 AI-Powered Translation Studio

A full-stack, AI-powered translation platform with Translation Memory (FAISS), RAG-based context retrieval, glossary enforcement, and a human-in-the-loop proofreading workflow.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI (Python 3.11+) |
| Relational DB | PostgreSQL via SQLAlchemy |
| Vector DB | FAISS (faiss-cpu) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| LLM | OpenAI GPT / Ollama (pluggable) |
| Frontend | React 18 + Vite |
| Auth | JWT (python-jose + passlib) |

## Project Structure

```
Translation-Studio/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # SQLAlchemy setup
│   │   ├── models/              # ORM models (user, project, segment, glossary, audit)
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # API endpoints (auth, projects, documents, translation, glossary, review)
│   │   └── services/            # Business logic (parser, quality, embeddings, TM, LLM, learning)
│   ├── requirements.txt
│   └── .env
└── frontend/
    ├── src/
    │   ├── App.jsx              # Router + auth state
    │   ├── index.css            # Design system (dark theme)
    │   ├── api/client.js        # Axios + JWT
    │   ├── components/          # Layout, Sidebar, Navbar
    │   └── pages/               # Login, Dashboard, ProjectView, TranslationView, Settings
    ├── package.json
    └── vite.config.js
```

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and npm
- **PostgreSQL** (running locally or remotely)

## Setup

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Edit .env with your DATABASE_URL and API keys
# Then run:
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000` with Swagger docs at `/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173`.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register a new user |
| POST | `/api/v1/auth/login` | Login and get JWT token |
| GET | `/api/v1/auth/me` | Get current user |
| CRUD | `/api/v1/projects/` | Manage projects |
| POST | `/api/v1/documents/{id}/upload` | Upload PDF/DOCX |
| GET | `/api/v1/documents/{id}/segments` | Get extracted segments |
| POST | `/api/v1/translation/{id}/translate` | Run translation pipeline |
| PUT | `/api/v1/review/segments/{id}` | Accept/edit/reject segment |
| CRUD | `/api/v1/glossary/{id}` | Manage glossary terms |
| GET | `/api/v1/review/audit/{id}` | View audit trail |

## Translation Pipeline

1. **Upload** → Parse PDF/DOCX, extract segments with structure tags
2. **Embed** → Generate vector embeddings (sentence-transformers)
3. **Search TM** → Query FAISS for similar previously-approved translations
4. **Classify** → Exact (≥99%), Fuzzy (75-99%), or New (<75%)
5. **Translate** → Route new segments to LLM with glossary + tone constraints
6. **Review** → Human proofreading: accept, edit, or reject
7. **Learn** → Approved pairs update Translation Memory automatically
