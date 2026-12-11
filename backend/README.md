# GHOST PAPER — Secure Examination Paper Management

A hackathon-ready full-stack reference implementation based on the VertechX 14.0 problem statement.
- Frontend: React + Vite
- Backend: FastAPI + SQLAlchemy
- Database: PostgreSQL (SQLite supported for local demo)
- Auth: JWT + role checks
- Paper rules: 3,000 questions, 10 topics, 40 setters, 500 centres, 90 questions/paper, 9/topic, <=6/setter
- Release: centre credential + 3-of-5 trustee approvals + trusted release time
- Leak analysis: partial/fuzzy matching with uncertainty reporting
- Audit: append-only hash-linked event records

## Quick start

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python seed_demo.py
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

Demo accounts (change passwords before any real use):
- admin@ghostpaper.local / ChangeMe123!
- trustee1@ghostpaper.local ... trustee5@ghostpaper.local / ChangeMe123!
- setter1@ghostpaper.local / ChangeMe123!
- centre001@ghostpaper.local / ChangeMe123!

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

Set `VITE_API_URL` if backend is not at http://localhost:8000.

## Security boundary / important limitations
This is a hackathon reference implementation, not a certified examination vault.
- A server-side timestamp is not an independent trusted-time service. Production must integrate a separately administered trusted timestamp authority/HSM and document clock/key custody assumptions.
- Three-of-five trustee approval is enforced as an authorization quorum. This project does not claim that ordinary database-held keys provide cryptographic threshold secrecy against a compromised server.
- The offline payload is a compact, signed, centre-bound release authorization token (not the 90-question paper). The encrypted paper must already be provisioned to a centre's secure offline device; payload <=200 bytes authorizes local unwrapping at/after T.
- Browser delivery cannot prevent screenshots, photography, or an authorized recipient copying content.
- Use TLS, managed secrets, hardware-backed key custody, independent audit storage, rate limits, backups, penetration testing and institutional approval before real exams.

## Repository integration
This ZIP is a self-contained implementation. It does not overwrite or modify your SPECTRA GitHub repository. Merge it into the agreed `front-clean` branch only after reviewing its current backend and adapting existing APIs.
