#!/usr/bin/env python3
"""Serve the Linux challenges page with a built-in terminal.

The terminal is an Ubuntu container (Docker). Use --local to get your own
computer's shell instead. Listens on 127.0.0.1 only, and only accepts
terminal connections from the page it served (origin and token checked).
"""
import argparse, base64, fcntl, hashlib, json, os, pty, secrets, signal, socket
import struct, subprocess, sys, termios, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.realpath(os.path.join(HERE, "web"))
IMAGE = "linux-lab"
VOLUME = "linux-lab-home"
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
TOKEN = secrets.token_urlsafe(18)
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css"}
MODE = "docker"
PORT = 8722


def recvn(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def recv_frame(sock):
    h = recvn(sock, 2)
    if not h:
        return None
    op, ln, masked = h[0] & 0x0F, h[1] & 0x7F, h[1] & 0x80
    if ln == 126:
        ln = struct.unpack(">H", recvn(sock, 2) or b"\0\0")[0]
    elif ln == 127:
        ln = struct.unpack(">Q", recvn(sock, 8) or b"\0" * 8)[0]
    mask = recvn(sock, 4) if masked else b"\0\0\0\0"
    data = recvn(sock, ln) if ln else b""
    if data is None or mask is None:
        return None
    if masked and ln:
        m = (mask * (ln // 4 + 1))[:ln]
        data = (int.from_bytes(data, "big") ^ int.from_bytes(m, "big")).to_bytes(ln, "big")
    return op, data


def send_frame(sock, lock, op, data):
    ln = len(data)
    if ln < 126:
        head = struct.pack(">BB", 0x80 | op, ln)
    elif ln < 65536:
        head = struct.pack(">BBH", 0x80 | op, 126, ln)
    else:
        head = struct.pack(">BBQ", 0x80 | op, 127, ln)
    with lock:
        sock.sendall(head + data)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/ws":
            return self.terminal(query)
        if path == "/":
            path = "/index.html"
        full = os.path.realpath(os.path.join(WEB, path.lstrip("/")))
        if not full.startswith(WEB + os.sep) or not os.path.isfile(full):
            return self.send_error(404)
        with open(full, "rb") as f:
            body = f.read()
        if full.endswith("index.html"):
            body = body.replace(b"__TOKEN__", TOKEN.encode()).replace(b"__MODE__", MODE.encode())
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(os.path.splitext(full)[1], "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def terminal(self, query):
        origin = self.headers.get("Origin", "")
        ok_origins = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
        params = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
        key = self.headers.get("Sec-WebSocket-Key")
        if origin not in ok_origins or not secrets.compare_digest(params.get("t", ""), TOKEN) or not key:
            return self.send_error(403)
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.wfile.flush()
        self.close_connection = True

        sock, lock = self.connection, threading.Lock()
        name = "linux-lab-" + secrets.token_hex(4)
        if MODE == "docker":
            cmd = ["docker", "run", "--rm", "-it", "--name", name, "--hostname", "linux",
                   "-v", f"{VOLUME}:/home/learner", IMAGE]
        else:
            cmd = [os.environ.get("SHELL", "/bin/bash"), "-l"]

        pid, fd = pty.fork()
        if pid == 0:
            os.environ["TERM"] = "xterm-256color"
            if MODE != "docker":
                os.chdir(os.path.expanduser("~"))
            try:
                os.execvp(cmd[0], cmd)
            finally:
                os._exit(127)

        def pump():
            while True:
                try:
                    out = os.read(fd, 65536)
                except OSError:
                    break
                if not out:
                    break
                try:
                    send_frame(sock, lock, 2, out)
                except OSError:
                    break
            try:
                send_frame(sock, lock, 8, b"")
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        threading.Thread(target=pump, daemon=True).start()
        try:
            while True:
                fr = recv_frame(sock)
                if fr is None or fr[0] == 8:
                    break
                op, data = fr
                if op == 9:
                    send_frame(sock, lock, 10, data)
                elif op == 1:
                    msg = json.loads(data.decode("utf-8", "replace"))
                    if "i" in msg:
                        b = msg["i"].encode()
                        while b:
                            b = b[os.write(fd, b):]
                    elif "r" in msg:
                        cols, rows = (max(1, int(v)) for v in msg["r"])
                        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
                        os.kill(pid, signal.SIGWINCH)
        except (OSError, ValueError):
            pass
        finally:
            self.cleanup(pid, fd, name)

    def cleanup(self, pid, fd, name):
        if MODE == "docker":
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        for sig in (signal.SIGHUP, signal.SIGKILL):
            try:
                os.kill(pid, sig)
            except OSError:
                break
            for _ in range(20):
                if os.waitpid(pid, os.WNOHANG)[0]:
                    break
                time.sleep(0.05)
            else:
                continue
            break
        try:
            os.close(fd)
        except OSError:
            pass


def ensure_image():
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("Docker is not running. Start Docker Desktop, or run with --local to use this computer's shell.")
    if subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode != 0:
        print("Building the Ubuntu practice image (first run only, about a minute)...")
        if subprocess.run(["docker", "build", "-t", IMAGE, HERE]).returncode != 0:
            sys.exit("Image build failed. See the output above.")


def main():
    global MODE, PORT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--local", action="store_true", help="use this computer's shell instead of Ubuntu in Docker")
    ap.add_argument("--no-open", action="store_true", help="do not open the browser")
    ap.add_argument("--reset-home", action="store_true", help="wipe the practice machine's saved home folder")
    a = ap.parse_args()
    PORT, MODE = a.port, "local" if a.local else "docker"
    if MODE == "docker":
        ensure_image()
        if a.reset_home:
            subprocess.run(["docker", "volume", "rm", "-f", VOLUME], capture_output=True)
            print("Practice home folder wiped.")
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    srv.daemon_threads = True
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Linux lab running at {url}  (terminal: {'Ubuntu in Docker' if MODE == 'docker' else 'this computer'})")
    print("Press Ctrl+C here to stop.")
    if not a.no_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
