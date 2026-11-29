"""Campus portal automation via the real login page, without third-party packages.

The return value deliberately distinguishes a submitted form from a confirmed
Internet connection. This module never guesses a vendor-specific login API.
"""
import base64
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request
from urllib.parse import urlsplit

PORTAL_HOST = "10.168.6.10"
PORTAL_URL = "http://10.168.6.10/a79.htm"


def _edge_path():
    candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    return next((str(p) for p in candidates if p.is_file()), None)


def _read_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        part = sock.recv(size - len(data))
        if not part:
            raise ConnectionError("Browser debugging connection closed")
        data.extend(part)
    return bytes(data)


class _WebSocket:
    def __init__(self, url):
        parsed = urlsplit(url)
        if parsed.scheme != "ws" or parsed.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError("Unexpected browser debugging address")
        self.sock = socket.create_connection((parsed.hostname, parsed.port), timeout=8)
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        target = parsed.path + (("?" + parsed.query) if parsed.query else "")
        request = (f"GET {target} HTTP/1.1\r\nHost: {parsed.netloc}\r\n"
                   f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
                   f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(request.encode("ascii"))
        response = bytearray()
        while not response.endswith(b"\r\n\r\n") and len(response) < 16384:
            response.extend(_read_exact(self.sock, 1))
        if not bytes(response).startswith(b"HTTP/1.1 101 "):
            self.sock.close()
            raise ConnectionError("Browser debugging handshake failed")
        self.next_id = 0

    def _send(self, payload, opcode=1):
        payload = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        n = len(payload)
        length = bytes([0x80 | n]) if n < 126 else (b"\xfe" + struct.pack("!H", n) if n < 65536 else b"\xff" + struct.pack("!Q", n))
        mask = secrets.token_bytes(4)
        encoded = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
        self.sock.sendall(bytes([0x80 | opcode]) + length + mask + encoded)

    def _receive(self):
        while True:
            head = _read_exact(self.sock, 2)
            opcode = head[0] & 15
            size = head[1] & 127
            if size == 126:
                size = struct.unpack("!H", _read_exact(self.sock, 2))[0]
            elif size == 127:
                size = struct.unpack("!Q", _read_exact(self.sock, 8))[0]
            if size > 8 * 1024 * 1024:
                raise ValueError("Unexpectedly large browser response")
            mask = _read_exact(self.sock, 4) if head[1] & 128 else None
            data = _read_exact(self.sock, size)
            if mask:
                data = bytes(byte ^ mask[i % 4] for i, byte in enumerate(data))
            if opcode == 9:
                self._send(data, 10)
            elif opcode == 8:
                raise ConnectionError("Browser closed debugging connection")
            elif opcode == 1:
                return json.loads(data.decode("utf-8"))

    def call(self, method, params=None):
        self.next_id += 1
        request_id = self.next_id
        self._send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            response = self._receive()
            if response.get("id") == request_id:
                if "error" in response:
                    raise RuntimeError("Browser automation failed")
                return response.get("result", {})

    def evaluate(self, code):
        result = self.call("Runtime.evaluate", {"expression": code, "returnByValue": True})
        if "exceptionDetails" in result:
            raise RuntimeError("Portal page script failed")
        return result.get("result", {}).get("value")

    def close(self):
        self.sock.close()


def _cleanup_when_closed(process, directory):
    process.wait()
    shutil.rmtree(directory, ignore_errors=True)


def login(account, password, operator, log=lambda _: None):
    """Open Edge, identify actual portal controls and submit once if unambiguous.

    Returns a dict with status submitted/manual/error and a human-readable
    message. 'submitted' never implies successful authentication.
    """
    if not account or not password or not operator:
        return {"status": "error", "message": "请填写学号、密码并选择运营商。"}
    edge = _edge_path()
    if not edge:
        return {"status": "error", "message": "未找到 Microsoft Edge，请手动打开校园网登录页。"}
    ws = None
    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        directory = tempfile.mkdtemp(prefix="campus-login-")
        try:
            process = subprocess.Popen([edge, "--no-first-run", "--no-default-browser-check",
                "--disable-extensions",
                "--remote-debugging-address=127.0.0.1", f"--remote-debugging-port={port}",
                f"--user-data-dir={directory}", "--new-window", PORTAL_URL],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        threading.Thread(target=_cleanup_when_closed, args=(process, directory), daemon=True).start()
        log("正在打开校园网认证页面……")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic() + 18
        target = None
        while time.monotonic() < deadline:
            try:
                with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=1) as response:
                    targets = json.load(response)
                target = next((item for item in targets if item.get("type") == "page" and
                               urlsplit(item.get("url", "")).hostname == PORTAL_HOST), None)
                if target:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(.4)
        if not target:
            return {"status": "manual", "message": "无法读取认证页面，请在打开的浏览器中手动登录。"}
        ws = _WebSocket(target["webSocketDebuggerUrl"])
        deadline = time.monotonic() + 20
        page_ready = False
        while time.monotonic() < deadline:
            # DevTools target URL can update before the old document is replaced.
            state = ws.evaluate("({host: location.hostname, protocol: location.protocol, ready: document.readyState})")
            if (isinstance(state, dict) and state.get("host") == PORTAL_HOST
                    and state.get("protocol") in ("http:", "https:")
                    and state.get("ready") == "complete"):
                page_ready = True
                break
            time.sleep(.3)
        if not page_ready:
            return {"status": "manual", "message": "等待校园网认证页面加载超时，请在浏览器手动登录。"}
        # Values are JSON-encoded inside the local debugging message, never in a
        # process command line or a URL. Do not return field values in results.
        args = json.dumps({"account": account, "password": password, "operator": operator}, ensure_ascii=True)
        script = r'''(() => {
            if (location.hostname !== '10.168.6.10' || !['http:', 'https:'].includes(location.protocol))
                return {status:'manual', message:'页面地址与校园网认证地址不符，请手动登录。'};
            const values = ARGS;
            const visible = e => !e.disabled && e.getClientRects().length > 0;
            const passwords = [...document.querySelectorAll('input[type="password"]')].filter(visible);
            const selects = [...document.querySelectorAll('select')].filter(visible);
            const inputs = [...document.querySelectorAll('input')].filter(e => visible(e) &&
                ['text','tel','email','number',''].includes((e.getAttribute('type') || '').toLowerCase()));
            const candidates = inputs.filter(e => /学号|账号|用户名|账号|user|account|student/i.test(
                [e.name,e.id,e.placeholder,e.getAttribute('aria-label')].join(' ')));
            const user = candidates.length === 1 ? candidates[0] : (inputs.length === 1 ? inputs[0] : null);
            const normalize = x => (x || '').trim().replace(/\s+/g, '');
            const matches = [];
            for (const select of selects) for (const opt of select.options)
                if (!opt.disabled && normalize(opt.textContent) === normalize(values.operator)) matches.push([select,opt]);
            const buttons = [...document.querySelectorAll('button,input[type="submit"],input[type="button"],a,[role="button"]')]
                .filter(e => visible(e) && /^(登录|登陆|上网|连接|login|signin)$/i.test(
                    normalize(e.innerText || e.value || e.getAttribute('aria-label') || '')));
            if (!user || passwords.length !== 1)
                return {status:'manual', message:'未能识别学号或密码输入框，请在浏览器手动登录。'};
            if (matches.length !== 1)
                return {status:'manual', message:'运营商名称与网页登录选项不一致，请核对后重试或手动登录。'};
            if (buttons.length !== 1)
                return {status:'manual', message:'未能识别唯一登录按钮，请在浏览器手动登录。'};
            function setValue(el, value) {
                const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                setter.call(el, value); el.dispatchEvent(new Event('input',{bubbles:true}));
                el.dispatchEvent(new Event('change',{bubbles:true}));
            }
            setValue(user, values.account); setValue(passwords[0], values.password);
            matches[0][0].value = matches[0][1].value;
            matches[0][0].dispatchEvent(new Event('change',{bubbles:true}));
            buttons[0].click();
            return {status:'submitted', message:'已提交认证，正在检查网络。'};
        })()'''.replace("ARGS", args)
        result = ws.evaluate(script)
        if isinstance(result, dict) and result.get("status") in ("submitted", "manual"):
            return result
        return {"status": "manual", "message": "未能确认页面状态，请在浏览器中手动登录。"}
    except Exception:
        return {"status": "manual", "message": "无法自动操作认证页面，请在浏览器中手动登录。"}
    finally:
        if ws:
            ws.close()
