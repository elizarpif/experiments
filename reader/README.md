# Reader

FastAPI app for language learners (es/en → ru), also served as a Telegram Mini App.
Run all commands from the repo root: the DB and word lists are opened by relative path.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

`.env` keys: `SECRET_KEY`, `TELEGRAM_BOT_TOKEN`; optional `GEMINI_MODEL` (default `gemini-3.5-flash-lite`).
Each user saves their own Gemini API key in the profile settings.

## Run locally

```bash
uvicorn main:app --reload --port 8000        # dev, auto-reload
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/   # expect 200
```

Wait for `Application startup complete.` in the log (first start can be slow: NLP models load).

Run in the background with a log file, then follow it:

```bash
nohup uvicorn main:app --port 8000 > uvicorn.log 2>&1 &
echo $!                      # remember the PID
tail -f uvicorn.log          # follow logs (Ctrl+C stops tailing, not the app)
tail -n 100 uvicorn.log      # last 100 lines
```

## Restart / stop a local server

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN   # who holds the port (shows PID)
kill <PID>                         # stop it, then start again
```

"Address already in use" means the old process is still alive: find it with `lsof`, stop it, restart.
Or start on another port: `uvicorn main:app --port 8001`.
After editing code without `--reload`, restart the server. Edits to `static/` apply on a hard refresh.

## Production (systemd)

```bash
sudo systemctl status reader
sudo systemctl restart reader
sudo journalctl -u reader -n 50 --no-pager        # app logs, last 50 lines
sudo journalctl -u reader -f                      # follow app logs live
```

Read the logs before restarting: they usually name the cause.

## Cloudflare tunnel

```bash
sudo systemctl enable cloudflared-tunnel          # start on boot
sudo systemctl start cloudflared-tunnel
sudo systemctl status cloudflared-tunnel
sudo systemctl restart cloudflared-tunnel
sudo journalctl -u cloudflared-tunnel -n 25 --no-pager
sudo journalctl -u cloudflared-tunnel -f          # follow tunnel logs live
```

### The app restarted but the tunnel already exists

The tunnel is a separate service from the app. Restarting `reader` does not touch it, and the tunnel
reconnects to `localhost:8000` by itself. Do **not** create a new tunnel.

1. Check the app is up: `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/`
2. Check the tunnel is up: `sudo systemctl status cloudflared-tunnel`
3. If the site gives 502/1033, restart the tunnel: `sudo systemctl restart cloudflared-tunnel`

Errors like "tunnel with name ... already exists" or a second `cloudflared` fighting the first:

```bash
cloudflared tunnel list                  # existing tunnels and their connectors
ps aux | grep [c]loudflared              # is another cloudflared already running?
cloudflared tunnel cleanup <NAME>        # drop stale connections of a dead connector
cloudflared tunnel run <NAME>            # reuse the existing tunnel instead of `create`
```

Use `tunnel run` on the existing name; `tunnel create` is only for the very first setup.
If the service is already running, don't start a second `cloudflared` by hand.
A quick tunnel (`cloudflared tunnel --url http://localhost:8000`) gets a new random URL on every start,
so the Telegram menu button must be updated each time (see below).

## Telegram Mini App

One-time, or whenever the public URL changes:

```bash
python scripts/set_telegram_menu.py https://your-domain.example/
```

## Chrome iphone

1. Open http://localhost:8000 in Chrome.
2. `Cmd+Option+I`, then `Cmd+Shift+M`. This is Device Toolbar.
3. Select «iPhone 14»
4. Reload page (`Cmd+Shift+R`).

## Tests

```bash
python -m unittest discover -s tests -t .
```
