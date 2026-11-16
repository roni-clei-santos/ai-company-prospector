"""Tests for scripts/gerar_painel.py: the follow-up item of "O que fazer agora" (fictitious data only).

Each case checks painel/data.json and the HTML of the panel served by scripts/servidor_painel.py (on a
port chosen by the system, in a temporary folder) and rendered by a headless browser (macOS: only Brave;
Linux/Windows: Chrome/Chromium), skipped when it is not installed.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import gerar_painel  # noqa: E402

SKIP_RENDER_REASON = "o navegador headless trava no runner macOS do GitHub; renderização testada no Linux, no Windows e localmente no macOS"
BRAVE_MACOS = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
NO_BROWSER_REASON = ("Brave não encontrado em /Applications/Brave Browser.app" if sys.platform == "darwin"
                     else "Chrome/Chromium não encontrado neste sistema")
# Never touch the keychain / password store of the machine (no "Keychain Not Found" pop-up on macOS).
BROWSER_ARGS = ["--headless=new", "--disable-gpu", "--use-mock-keychain", "--password-store=basic"]


def _browser_candidates():
    """macOS: ONLY Brave (never Google Chrome, never a download). Windows (from environment variables) and Linux:
    Google Chrome / Chromium, as on GitHub Actions."""
    if sys.platform == "darwin":
        return [BRAVE_MACOS]
    found = []
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData"):
        base = os.environ.get(var)
        if base:
            found.append(str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"))
    found += [shutil.which(name) or "" for name in ("google-chrome", "google-chrome-stable", "chromium", "chrome")]
    return found


BROWSER = next((p for p in _browser_candidates() if p and Path(p).exists()), None)
DUMP_TIMEOUT = 30


def _ws_connect(ws_url, timeout):
    """Minimal WebSocket client (standard library only) for the DevTools protocol."""
    import base64
    import socket
    from urllib.parse import urlparse
    u = urlparse(ws_url)
    sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                  f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    head = b""
    while b"\r\n\r\n" not in head:
        chunk = sock.recv(1)
        if not chunk:
            raise OSError("DevTools handshake failed")
        head += chunk
    if b" 101 " not in head.split(b"\r\n", 1)[0]:
        raise OSError("DevTools handshake refused")
    return sock


def _ws_exact(sock, n):
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise OSError("DevTools connection closed")
        data += chunk
    return data


def _ws_send(sock, text):
    import struct
    payload, mask = text.encode(), os.urandom(4)
    n = len(payload)
    head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                            bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else
                            bytes([0x80 | 127]) + struct.pack(">Q", n))
    sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


def _ws_recv(sock):
    import struct
    message = b""
    while True:
        b0, b1 = _ws_exact(sock, 2)
        n = b1 & 0x7F
        n = struct.unpack(">H", _ws_exact(sock, 2))[0] if n == 126 else struct.unpack(">Q", _ws_exact(sock, 8))[0] if n == 127 else n
        data = _ws_exact(sock, n)
        if b0 & 0x0F in (0x1, 0x0):
            message += data
            if b0 & 0x80:
                return message.decode("utf-8", errors="replace")


def _dump_dom_devtools(url, profile):
    """Brave (macOS): its --dump-dom never returns, so read the DOM through the DevTools protocol instead
    (load the page, wait for readyState "complete" and a DOM that stops changing, like --virtual-time-budget)."""
    import time
    import urllib.request
    proc = subprocess.Popen([BROWSER, *BROWSER_ARGS, f"--user-data-dir={profile}", "--no-first-run",
                             "--no-default-browser-check", "--remote-debugging-port=0", url],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + DUMP_TIMEOUT
    try:
        port_file = Path(profile) / "DevToolsActivePort"
        while not port_file.exists() or not port_file.read_text().strip():
            if time.time() > deadline:
                raise subprocess.TimeoutExpired(proc.args, DUMP_TIMEOUT)
            time.sleep(0.1)
        port = port_file.read_text().split()[0]
        page = None
        while page is None:
            if time.time() > deadline:
                raise subprocess.TimeoutExpired(proc.args, DUMP_TIMEOUT)
            targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5).read())
            page = next((t for t in targets if t.get("type") == "page" and t.get("url", "").startswith(url[:20])), None)
            if page is None:
                time.sleep(0.1)
        sock = _ws_connect(page["webSocketDebuggerUrl"], timeout=DUMP_TIMEOUT)
        try:
            msg_id, last, stable_since = 0, None, None
            while True:
                if time.time() > deadline:
                    raise subprocess.TimeoutExpired(proc.args, DUMP_TIMEOUT)
                msg_id += 1
                _ws_send(sock, json.dumps({"id": msg_id, "method": "Runtime.evaluate", "params": {
                    "expression": "document.readyState === 'complete' ? document.documentElement.outerHTML : ''",
                    "returnByValue": True}}))
                while True:
                    reply = json.loads(_ws_recv(sock))
                    if reply.get("id") == msg_id:
                        break
                html = reply.get("result", {}).get("result", {}).get("value") or ""
                if html and html == last:
                    if time.time() - stable_since >= 1.0:
                        return html
                else:
                    last, stable_since = html, time.time()
                time.sleep(0.2)
        finally:
            sock.close()
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


def dump_dom(url):
    """DOM of `url` after its scripts ran, in a temporary profile (never the user's browser profile).
    macOS: Brave through the DevTools protocol. Linux/Windows: Chrome/Chromium --dump-dom, as before."""
    if not BROWSER:
        pytest.skip(NO_BROWSER_REASON)
    profile = tempfile.mkdtemp(prefix="browser-test-")
    try:
        if sys.platform == "darwin":
            return _dump_dom_devtools(url, profile)
        return subprocess.run([BROWSER, *BROWSER_ARGS, f"--user-data-dir={profile}", "--no-first-run",
                               "--no-default-browser-check", "--virtual-time-budget=3000", "--dump-dom", url],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=DUMP_TIMEOUT).stdout
    finally:
        shutil.rmtree(profile, ignore_errors=True)

ROUND_HEAD = """# Rodada de 11/11/2026: 3 empresas (#1 a #3)

## Envios que encontrei (registrados)
- Responderam em 10/11: Recrutadora Exemplo (#1) pediu o currículo

## Resumo
- **Status:** 3 RASCUNHOS_CRIADOS.
- **Candidaturas enviadas:** 0.
- **Rascunhos novos:** 1 e-mail e 2 mensagens de LinkedIn.

## Empresa por empresa

| # | Empresa | Status | Motivo (1 linha) | Candidaturas |
|---|---|---|---|---|
| 1 | Loja Exemplo 1 | RASCUNHOS_CRIADOS | teste | Nenhuma |
| 2 | Loja Exemplo 2 | RASCUNHOS_CRIADOS | teste | Nenhuma |
| 3 | Loja Exemplo 3 | RASCUNHOS_CRIADOS | teste | Nenhuma |

## O que depende do candidato
1. Enviar as 2 mensagens de LinkedIn.
"""
WITH_FOLLOWUPS = ROUND_HEAD + """2. Follow-ups opcionais, só se não houver resposta:
   - Recrutadora Exemplo (Loja Exemplo 1, #1): a partir de 12/11/2026;
   - Loja Exemplo 2 (#2) e Gerente Exemplo (Loja Exemplo 3, #3): a partir de 20/11/2026.
3. Conferir o e-mail da Loja Exemplo 2.
"""
WITHOUT_FOLLOWUPS = ROUND_HEAD + """2. Follow-ups opcionais, só se não houver resposta:
3. Conferir o e-mail da Loja Exemplo 2.
"""


def make_project(tmp_path, monkeypatch, round_text):
    monkeypatch.setenv("PROSPECT_DIR", str(tmp_path))
    (tmp_path / "controle").mkdir()
    (tmp_path / "relatorios").mkdir()
    (tmp_path / "painel").mkdir()
    shutil.copy(REPO / "painel" / "index.html", tmp_path / "painel" / "index.html")
    (tmp_path / "controle" / "progresso.json").write_text(json.dumps({
        "data_corte": "2026-11-09", "historico": [],
        "empresas": [{"numero": n, "empresa": f"Loja Exemplo {n}", "status": "RASCUNHOS_CRIADOS",
                      "data": "2026-11-11", "atualizado_em": "2026-11-11 10:00"} for n in (1, 2, 3)]}))
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Empresas"
    ws.append(["#", "Empresa", "Tipo", "Status"])
    for n in range(1, 6):
        ws.append([n, f"Loja Exemplo {n}", "Marca/varejista que usa a tecnologia", "RASCUNHOS_CRIADOS" if n <= 3 else None])
    wb.save(tmp_path / "relatorio-final.xlsx")
    (tmp_path / "relatorios" / "rodada-2026-11-11.md").write_text(round_text, encoding="utf-8")
    gerar_painel.main(["--no-open"])
    return json.loads((tmp_path / "painel" / "data.json").read_text(encoding="utf-8"))


def dump_panel(root, today=None):
    """DOM of the panel served by the real server (port 0, temporary project) after its scripts ran."""
    import threading
    import servidor_painel
    if not BROWSER:
        pytest.skip(NO_BROWSER_REASON)
    srv = servidor_painel.make_server(root, 0, today=today)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        return dump_dom(f"http://127.0.0.1:{srv.server_address[1]}/")
    except subprocess.TimeoutExpired:
        # Only skip on GitHub Actions AND macOS (both at once); anywhere else the render stays mandatory.
        if os.environ.get("CI") == "true" and sys.platform == "darwin":
            pytest.skip(SKIP_RENDER_REASON)
        raise
    finally:
        srv.shutdown()
        srv.server_close()


def render(tmp_path):
    out = dump_panel(tmp_path)
    m = re.search(r'<ol class="todo">(.*?)</ol>', out, re.S)
    assert m, "to-do list not rendered"
    return m.group(1)


def test_with_followups(tmp_path, monkeypatch):
    data = make_project(tmp_path, monkeypatch, WITH_FOLLOWUPS)
    todo = data["rodada"]["o_que_fazer"]
    assert [t["texto"] for t in todo] == [
        "Enviar as 2 mensagens de LinkedIn.",
        "Follow-ups opcionais, só se não houver resposta:",
        "Conferir o e-mail da Loja Exemplo 2.",
    ]
    assert todo[1]["subitens"] == ["12/11 — Loja Exemplo 1 (#1)", "20/11 — Loja Exemplo 2 (#2) e Loja Exemplo 3 (#3)"]
    assert len(data["followups"]) == 2
    html = render(tmp_path)
    assert html.count('<ul class="sub">') == 1
    assert "12/11 — Loja Exemplo 1 (#1)" in html
    assert "20/11 — Loja Exemplo 2 (#2) e Loja Exemplo 3 (#3)" in html


def test_without_followups(tmp_path, monkeypatch):
    data = make_project(tmp_path, monkeypatch, WITHOUT_FOLLOWUPS)
    todo = data["rodada"]["o_que_fazer"]
    assert [t["texto"] for t in todo] == ["Enviar as 2 mensagens de LinkedIn.", "Conferir o e-mail da Loja Exemplo 2."]
    assert data["followups"] == []
    html = render(tmp_path)
    assert "Follow-ups" not in html
    assert '<ul class="sub">' not in html
    # an <ol> numbers its <li> items itself: two top-level items -> 1. and 2.
    assert len(re.findall(r"<li>", html)) == 2


def test_followup_label_formats():
    lab = gerar_painel.followup_label
    assert lab({"quem": "Tech Lead Exemplo (Agência Exemplo 7, #27)", "data": "2026-11-18"}) == "18/11 — Agência Exemplo 7 (#27)"
    assert lab({"quem": "Loja Exemplo 9 (#9)", "data": "2026-11-20"}) == "20/11 — Loja Exemplo 9 (#9)"
    assert lab({"quem": "Alguém sem número", "data": "2026-12-01"}) == "01/12 — Alguém sem número"


def test_opens_browser_unless_no_open(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(gerar_painel.webbrowser, "open", lambda uri: calls.append(uri) or True)
    monkeypatch.setattr(gerar_painel, "ensure_server", lambda root: "http://127.0.0.1:50000/")
    make_project(tmp_path, monkeypatch, WITH_FOLLOWUPS)  # uses --no-open
    assert calls == []
    gerar_painel.main([])
    assert calls == ["http://127.0.0.1:50000/"]  # only through the server, never the file


def test_macos_render_uses_only_brave(monkeypatch):
    """On macOS the panel is rendered ONLY with Brave: never Google Chrome (not even from the PATH)."""
    monkeypatch.setattr(sys, "platform", "darwin")
    assert _browser_candidates() == ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
    assert "--use-mock-keychain" in BROWSER_ARGS and "--password-store=basic" in BROWSER_ARGS
