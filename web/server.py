#!/usr/bin/env python3
"""Prise Web: serve a interface do Prise para o iPhone (ou qualquer navegador da rede)
e roda o yt-dlp/ffmpeg aqui no Mac. Só biblioteca padrão do Python.

    python3 server.py            # porta 8642
    PRISE_PORT=9000 python3 server.py

Segurança
- Toda rota /api exige a chave guardada em ~/Library/Application Support/Prise/web-key
  (cabeçalho X-Prise-Key ou ?k=). Quem não tem a chave só vê a página vazia.
- Os comandos são fixos; o navegador só escolhe formato, resolução, trecho e o link.
  O link vai depois de "--" e nada passa por shell.
- Arquivos só são servidos de dentro da pasta de destino.
"""
import base64, json, os, re, secrets, shutil, socket, subprocess, sys, threading, time, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote

HOME = os.path.expanduser("~")
APP_DIR = os.path.join(HOME, "Library", "Application Support", "Prise")
CACHE = os.path.join(HOME, "Library", "Caches", "Prise", "web")
DEST = os.path.realpath(os.path.expanduser(os.environ.get("PRISE_DEST", "~/Downloads/Prise")))
PORT = int(os.environ.get("PRISE_PORT", "8642"))
HERE = os.path.dirname(os.path.realpath(__file__))
PAGE = os.path.join(HERE, "..", "index.html")
DIRS = ["/opt/homebrew/bin", "/usr/local/bin", os.path.join(HOME, ".local/bin"), "/usr/bin"]
ENV = {"PATH": ":".join(DIRS) + ":/bin:/usr/sbin:/sbin", "HOME": HOME, "USER": os.environ.get("USER", ""),
       "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8", "HOMEBREW_NO_ENV_HINTS": "1", "NONINTERACTIVE": "1"}
COOKIES = {"", "chrome", "safari", "firefox", "brave", "edge", "arc"}
GIF = {640: (15, 720), 480: (15, 720), 320: (12, 480)}
PROG_T = "download:PROG|%(progress.downloaded_bytes)s|%(progress.total_bytes)s|%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s"
PHASE = {"Merger": "Juntando vídeo e áudio", "FFmpegMerger": "Juntando vídeo e áudio",
         "ExtractAudio": "Convertendo para MP3", "FFmpegExtractAudio": "Convertendo para MP3"}


def tool(name):
    for d in DIRS:
        p = os.path.join(d, name)
        if os.access(p, os.X_OK):
            return p
    return None


def key():
    os.makedirs(APP_DIR, exist_ok=True)
    f = os.path.join(APP_DIR, "web-key")
    if not os.path.exists(f):
        with open(f, "w") as fh:
            fh.write(secrets.token_urlsafe(18))
        os.chmod(f, 0o600)
    return open(f).read().strip()


KEY = key()
JOBS = {}
LOCK = threading.Lock()


def fid(path):  # file id = path relative to DEST, base64url
    return base64.urlsafe_b64encode(os.path.relpath(path, DEST).encode()).decode().rstrip("=")


def unfid(s):
    try:
        rel = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode()
    except Exception:
        return None
    p = os.path.realpath(os.path.join(DEST, rel))
    return p if p.startswith(DEST + os.sep) and os.path.isfile(p) else None


def num(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def clean(s):
    return (re.sub(r"\s+", " ", re.sub(r'[/\\:*?"<>|\x00-\x1f]', " ", str(s or ""))).strip()[:90]) or "video"


def valid_url(u):
    u = (u or "").strip()
    return u if re.match(r"^https?://\S+$", u) and len(u) < 2048 else None


class Job:
    def __init__(self, label, kind):
        self.id = uuid.uuid4().hex[:12]
        self.label, self.kind = label, kind
        self.phase = "Baixando áudio" if kind == "a" else "Baixando vídeo"
        self.pct, self.speed, self.eta = 0.0, "", ""
        self.file, self.err, self.done, self.cancel = "", "", False, False
        self.proc, self.n, self.last = None, 0, 0.0

    def view(self):
        return {"id": self.id, "phase": self.phase, "pct": self.pct, "speed": self.speed, "eta": self.eta,
                "done": self.done, "err": self.err, "cancel": self.cancel,
                "file": fid(self.file) if self.file else "", "name": os.path.basename(self.file)}

    def run(self, cmd, on_line=None):
        if self.cancel:
            return -1, ""
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             env=ENV, text=True, errors="replace", bufsize=1)
        self.proc = p
        tail = []
        for line in p.stdout:
            line = line.rstrip("\r\n")
            tail = (tail + [line])[-40:]
            if on_line:
                on_line(line)
        p.wait()
        self.proc = None
        return p.returncode, "\n".join(tail)


def bytes_h(n):
    if not n:
        return ""
    u = ["B", "KB", "MB", "GB"]
    i = 0
    while n >= 1000 and i < 3:
        n /= 1000
        i += 1
    return f"{n:.1f}".replace(".", ",").replace(",0", "") + " " + u[i]


def dur(s):
    s = int(round(s or 0))
    return f"{s // 60}:{s % 60:02d}" if s < 3600 else f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def common(o):
    a = ["--ignore-config", "--newline", "--progress", "--no-simulate", "--no-mtime", "--no-colors", "--no-playlist",
         "--ffmpeg-location", tool("ffmpeg") or "ffmpeg", "--progress-template", PROG_T,
         "--progress-template", "postprocess:POST|%(progress.postprocessor)s", "--print", "after_move:FILE|%(filepath)s"]
    if o["cookies"]:
        a += ["--cookies-from-browser", o["cookies"]]
    if o["pi"]:
        a += ["--playlist-items", str(o["pi"])]
    return a


def work(job, o):
    yd, ff = tool("yt-dlp"), tool("ffmpeg")
    kind, val = o["kind"], o["val"]

    def prog(l):
        if l.startswith("PROG|"):
            p = l.split("|")
            dl, tot = num(p[1]), num(p[2]) or num(p[3])
            pct = min(1.0, dl / tot) if dl is not None and tot else None
            if pct is not None:
                if job.last > 0.5 and pct < job.last - 0.3:
                    job.n += 1
                    if kind == "v":
                        job.phase = "Baixando áudio"
                job.last = pct
            job.pct = pct
            sp, et = num(p[4]), num(p[5])
            job.speed = bytes_h(sp) + "/s" if sp else ""
            job.eta = dur(et) + " restantes" if et is not None else ""
            if pct is not None and pct >= 0.999 and ((kind == "v" and job.n >= 1) or kind == "a"):
                job.phase = "Juntando vídeo e áudio" if kind == "v" else "Convertendo para MP3"
                job.pct, job.speed, job.eta = None, "", ""
        elif l.startswith("POST|"):
            n = l[5:].strip()
            if n not in ("MoveFiles", "NA") and kind != "g":
                job.phase, job.pct, job.speed, job.eta = PHASE.get(n, "Finalizando"), None, "", ""
        elif l.startswith("FILE|"):
            job.file = l[5:].strip()

    try:
        os.makedirs(DEST, exist_ok=True)
        if kind == "v":
            f = f"bv*[height<={val}]+ba/b[height<={val}]/b" if val else "bv*+ba/b"
            cmd = [yd, *common(o), "-P", DEST, "-o", "%(title).90B [%(id)s] %(height&{}p|video)s.%(ext)s",
                   "-f", f, "--merge-output-format", "mp4"]
            if o["h264"]:
                cmd += ["-S", "res,vcodec:h264,acodec:aac"]
            code, tail = job.run(cmd + ["--", o["url"]], prog)
        elif kind == "a":
            cmd = [yd, *common(o), "-P", DEST, "-o", "%(title).90B [%(id)s] audio.%(ext)s",
                   "-f", "ba/b", "-x", "--audio-format", "mp3", "--audio-quality", f"{val}K"]
            code, tail = job.run(cmd + ["--", o["url"]], prog)
        else:
            fps, srcres = GIF[val]
            # Pasta só desta tarefa: dois GIFs ao mesmo tempo não escrevem no mesmo arquivo
            # (antes, o nome era fixo e um apagava o vídeo do outro no meio do caminho).
            tmp = os.path.join(CACHE, "gif-" + job.id)
            shutil.rmtree(tmp, ignore_errors=True)
            os.makedirs(tmp, exist_ok=True)
            try:
                cmd = [yd, *common(o), "--force-overwrites", "-P", tmp, "-o", "gif-source.%(ext)s",
                       "-f", "bv*/b", "-S", f"res:{srcres}", "--", o["url"]]
                code, tail = job.run(cmd, prog)
                src, job.file = job.file, ""
                if code == 0 and src and os.path.isfile(src):
                    a, b = o["a"], o["b"]
                    out = os.path.join(DEST, f"{clean(o['title'])} [{clean(o['id'])}] gif {val}px {a:g}-{b:g}s.gif")
                    job.phase, job.pct, job.speed, job.eta = "Gerando GIF", None, "", ""
                    vf = (f"fps={fps},scale='if(gte(iw,ih),{val},-1)':'if(gte(iw,ih),-1,{val})':flags=lanczos,"
                          "split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=diff[p];"
                          "[s1][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")
                    code, tail = job.run([ff, "-hide_banner", "-nostdin", "-y", "-ss", f"{a:g}", "-t", f"{b - a:g}",
                                          "-i", src, "-vf", vf, "-loop", "0", out])
                    if code == 0:
                        job.file = out
                    elif job.cancel and os.path.exists(out):
                        os.remove(out)
                elif code == 0:
                    code, tail = 1, "ERROR: yt-dlp não entregou o vídeo"
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        if not job.cancel and (code != 0 or not job.file):
            job.err = tail or f"terminou com código {code}"
    except Exception as e:  # noqa: BLE001
        job.err = f"ERROR: {e}"
    job.done = True


def analyze(url, cookies):
    yd = tool("yt-dlp")
    if not yd:
        return {"err": "yt-dlp não encontrado no Mac. Rode: brew install yt-dlp ffmpeg"}
    cmd = [yd, "-J", "--no-warnings", "--ignore-config", "--no-playlist"]
    if cookies:
        cmd += ["--cookies-from-browser", cookies]
    try:
        r = subprocess.run(cmd + ["--", url], capture_output=True, text=True, errors="replace", env=ENV, timeout=120)
    except subprocess.TimeoutExpired:
        return {"err": "ERROR: Unable to download: timed out"}
    return {"out": r.stdout, "err": r.stderr[-20000:]}


def versions():
    out = {"dest": DEST.replace(HOME, "~", 1)}
    for n, args, rx in (("yt-dlp", ["--version"], r"(\S+)"), ("ffmpeg", ["-hide_banner", "-version"], r"ffmpeg version (\S+)"),
                        ("brew", ["--version"], r"Homebrew (\S+)")):
        p = tool(n)
        v = ""
        if p:
            try:
                m = re.search(rx, subprocess.run([p, *args], capture_output=True, text=True, env=ENV, timeout=20).stdout)
                v = m.group(1) if m else ""
            except Exception:  # noqa: BLE001
                pass
        out[n] = {"path": p, "v": v}
    return out


class H(BaseHTTPRequestHandler):
    server_version = "PriseWeb"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def authed(self, q):
        k = self.headers.get("X-Prise-Key") or (q.get("k") or [""])[0]
        return secrets.compare_digest(k, KEY)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100_000:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:  # noqa: BLE001
            return {}

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            html = open(PAGE, encoding="utf-8").read()
            html = html.replace("<head>", "<head>\n<script>window.PRISE_WEB=1</script>", 1)
            return self.send(200, html.encode(), "text/html; charset=utf-8")
        if not u.path.startswith("/api/"):
            return self.send(404, {"err": "não encontrado"})
        if not self.authed(q):
            return self.send(401, {"err": "chave"})
        if u.path == "/api/tools":
            return self.send(200, versions())
        if u.path == "/api/job":
            j = JOBS.get((q.get("id") or [""])[0])
            return self.send(200, j.view()) if j else self.send(404, {"err": "tarefa não encontrada"})
        if u.path == "/api/file":
            p = unfid((q.get("f") or [""])[0])
            if not p:
                return self.send(404, {"err": "O arquivo não está mais na pasta do Prise no Mac."})
            return self.file(p, bool(q.get("dl")))
        return self.send(404, {"err": "não encontrado"})

    def file(self, p, dl):
        ext = os.path.splitext(p)[1].lower()
        ctype = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".gif": "image/gif", ".m4a": "audio/mp4",
                 ".webm": "video/webm", ".mkv": "video/x-matroska"}.get(ext, "application/octet-stream")
        size = os.path.getsize(p)
        name = os.path.basename(p)
        disp = ("attachment" if dl else "inline") + f"; filename*=UTF-8''{quote(name)}"
        start, end = 0, size - 1
        rng = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        code = 200
        if rng and size:  # iOS Safari só toca vídeo se o servidor aceitar Range
            s, e = rng.groups()
            if s:
                start, end = int(s), min(int(e) if e else size - 1, size - 1)
            else:
                start = max(0, size - int(e or 0))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Disposition", disp)
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(p, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if not self.authed(q):
            return self.send(401, {"err": "chave"})
        b = self.body()
        cookies = b.get("cookies") if b.get("cookies") in COOKIES else ""
        if u.path == "/api/analyze":
            url = valid_url(b.get("url"))
            return self.send(200, analyze(url, cookies) if url else {"err": "Unsupported URL"})
        if u.path == "/api/job":
            url = valid_url(b.get("url"))
            kind = b.get("kind")
            try:
                val = int(b.get("val") or 0)
                pi = int(b.get("pi") or 0)
                a, bb = float(b.get("a") or 0), float(b.get("b") or 0)
            except (TypeError, ValueError):
                return self.send(400, {"err": "parâmetros inválidos"})
            if not url or kind not in ("v", "a", "g"):
                return self.send(400, {"err": "parâmetros inválidos"})
            if kind == "a" and val not in (320, 192, 128):
                return self.send(400, {"err": "qualidade inválida"})
            if kind == "g" and (val not in GIF or not (0 <= a < bb and bb - a <= 60)):
                return self.send(400, {"err": "Trecho inválido: até 60 segundos, com o fim depois do início."})
            if kind == "v" and not (0 <= val <= 10000):
                return self.send(400, {"err": "resolução inválida"})
            o = {"url": url, "kind": kind, "val": val, "pi": max(0, pi), "a": a, "b": bb, "cookies": cookies,
                 "h264": bool(b.get("h264", True)), "title": b.get("title") or "", "id": b.get("id") or ""}
            job = Job(str(b.get("label") or ""), kind)
            with LOCK:
                JOBS[job.id] = job
                for k in [k for k, j in JOBS.items() if j.done][:-20]:
                    JOBS.pop(k, None)
            threading.Thread(target=work, args=(job, o), daemon=True).start()
            return self.send(200, job.view())
        if u.path == "/api/cancel":
            j = JOBS.get(b.get("id") or "")
            if j:
                j.cancel = True
                if j.proc:
                    j.proc.kill()
            return self.send(200, {"ok": True})
        if u.path == "/api/update":
            yd, brew = tool("yt-dlp"), tool("brew")
            if not yd and not brew:
                return self.send(400, {"err": "Não achei o yt-dlp nem o Homebrew neste Mac."})
            via = brew and re.search(r"homebrew|usr/local", yd or "", re.I)
            cmd = [brew, "upgrade", "yt-dlp"] if via else [yd, "-U"]
            # sem isto, estourar o tempo derrubava a conexão e a tela ficava esperando sem fim
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", env=ENV, timeout=600)
            except subprocess.TimeoutExpired:
                return self.send(200, {"code": 1, "log": "A atualização passou de 10 minutos e foi interrompida. Tente de novo pelo Terminal."})
            except OSError as e:
                return self.send(200, {"code": 1, "log": f"Não consegui rodar a atualização: {e}"})
            return self.send(200, {"code": r.returncode, "log": (r.stdout + r.stderr)[-8000:]})
        return self.send(404, {"err": "não encontrado"})


def main():
    host = socket.gethostname().split(".")[0]
    try:
        host = subprocess.run(["/usr/sbin/scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip() or host
    except Exception:  # noqa: BLE001
        pass
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    srv.daemon_threads = True
    # A chave só aparece no Terminal. Rodando pelo LaunchAgent, a saída vai para
    # ~/Library/Logs/Prise/web.log — e chave em arquivo de log é chave entregue.
    if sys.stdout.isatty():
        print(f"Prise Web no ar. No iPhone (mesmo Wi-Fi), abra:\n  http://{host}.local:{PORT}/?k={KEY}\nArquivos em {DEST}", flush=True)
    else:
        print(f"Prise Web no ar em http://{host}.local:{PORT} (porta {PORT}). "
              f"Para pegar o endereço com a chave: prise-web link\nArquivos em {DEST}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
