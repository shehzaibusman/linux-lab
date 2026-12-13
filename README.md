# Linux lab

40 beginner Linux challenges with a real terminal built into the page. Runs only on this computer.

## Start

```bash
./start.sh
```

This opens http://127.0.0.1:8722 in your browser. Press Ctrl+C in the terminal window to stop.

- **Needs:** Docker Desktop running, and Python 3 (already on macOS). The first start builds a small Ubuntu image (about a minute).
- **The terminal** is an Ubuntu 24.04 container. You're user `learner`, with sudo and no password. Your home folder is kept in the Docker volume `linux-lab-home`.

## Options

| Command | What it does |
|---|---|
| `./start.sh --reset-home` | Wipe the practice home folder and start fresh |
| `./start.sh --local` | Use this Mac's own shell instead of Ubuntu (careful: real files) |
| `./start.sh --port 9000` | Use another port |
| `./start.sh --no-open` | Don't open the browser automatically |

## Remove everything

```bash
docker image rm linux-lab
docker volume rm linux-lab-home
```

The server listens on 127.0.0.1 only. It accepts terminal connections only from the page it served, using an origin check plus a random token that changes on every start.
