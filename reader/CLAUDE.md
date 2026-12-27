# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Reader": a FastAPI app for language learners (Spanish `es` / English `en` → Russian). A user pastes a chapter of text; the server flags rare words and idiomatic phrases, the user saves them to a personal vocabulary, and can get translations/breakdowns on demand. Served as a web UI and as a Telegram Mini App. UI strings, prompts, and comments are mostly in Russian.

## Commands

```bash
source .venv/bin/activate && pip install -r requirements.txt
uvicorn main:app --reload --port 8000        # dev server
python scripts/set_telegram_menu.py https://your-domain/   # one-time: point bot menu button at the Mini App
```

Production runs as systemd units (`reader`, `cloudflared-tunnel`): `sudo systemctl restart reader`, `sudo journalctl -u cloudflared-tunnel -n 25 --no-pager`.

Tests: `python -m unittest discover -s tests -t .` (stdlib unittest, fake repositories, no network/NLP models; `requirements-dev.txt` lists pytest, which also runs them).

Required `.env` keys: `SECRET_KEY` (JWT signing; has an insecure fallback in `src/config/settings.py`, logged as a warning), `TELEGRAM_BOT_TOKEN` (Mini App login). `.env` is not to be read or committed.

## Architecture

Clean Architecture under `src/` (dependency rule: api -> domain <- infra; the domain imports neither). `main.py` in the repo root is a shim re-exporting `src.main.app`, so `uvicorn main:app` still works. Run from the repo root (relative paths such as `lexical_hub.db`, `*_top50k.txt` depend on the CWD).

- `src/domain/` — `entities.py`, `exceptions.py` (DomainError tree), `ports.py` (abstract repositories/gateways: users, vocabulary, explain, translate, text analyzer, hasher, token issuer), `services.py` (Auth, Vocabulary, Analysis, Explain, Translation), `telegram_auth.py` (initData HMAC validation).
- `src/infra/` — raw `sqlite3` repositories (`sqlite_repositories.py`, `db.py` with schema/migrations in `init_db`), PBKDF2 hasher + JWT issuer (`security.py`), Gemini explainer (`gemini_explainer.py`, prompt and `RESULT:/ПЕРЕВОД:/СОСТАВ:` regex parser must stay in sync), offline Argos translator, spaCy `MultilingualNLPService`. `users.gemini_api_key` stores the user's Gemini key; model comes from `GEMINI_MODEL` env (default `gemini-2.5-flash`).
- `src/config/` — `settings.py` (env loading) and `container.py` (hand-written composition root, `build_container`).
- `src/api/` — routers (auth, vocab, text, static), pydantic `schemas.py`, `dependencies.py` (FastAPI `Depends` on services stored in `app.state.container`), `error_handlers.py` (domain exception -> HTTP status).
- `src/main.py` — `create_app(settings, container)`; the lifespan builds the container, runs `init_db` and downloads Argos packages. Passing a `container` (tests) skips the heavy startup.
- `tests/` — `fakes.py` (in-memory ports + `make_client()`), API and sqlite tests.

`get_current_user` returns the username, used as `user_id` throughout. Vocabulary update/delete check ownership. Login paths: password (`/api/auth/register`, `/login`) and Telegram Mini App (`/api/auth/telegram`).

## Gotchas

- spaCy models and Argos packages are large; startup is slow and needs network on first run.
