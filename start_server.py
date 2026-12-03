#!/usr/bin/env python3
"""
🥩 KÖFTECİ YUSUF FUTSAL - MULTI-PLATFORM HEADLESS HOST 🥩

- Windows, Linux, macOS & Termux
- Hangi tarayıcı varsa onu kullanır: Google Chrome, Chromium, Edge, Brave,
  Vivaldi veya Playwright'ın indirdiği Chromium. Biri açılmazsa sıradakini dener.
- Her çalıştırmada temiz, geçici bir tarayıcı profili kullanır
  (eski/takılı kalmış tarayıcı süreçleri yüzünden "Çıkış kodu: 0" hatası olmaz).
- Oyuncu istatistiklerini ve kara listeyi stats.json dosyasına kaydeder.
- Tarayıcı çökerse otomatik yeniden başlatır.

Kullanım:
    python start_server.py                # token sorar
    python start_server.py <TOKEN>
    HAXBALL_TOKEN=<TOKEN> python start_server.py
    CHROME_PATH=/yol/chrome python start_server.py   # tarayıcıyı elle seç
"""

import glob
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass
    try:
        os.system("")  # Windows konsolunda ANSI renklerini etkinleştir
    except Exception:
        pass
else:
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BOT_FILE = os.path.join(SCRIPT_DIR, "bot_script.js")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
STATS_FILE = os.path.join(SCRIPT_DIR, "stats.json")
PROFILE_PREFIX = "kofteci_haxball_profile_"
HEADLESS_URL = "https://www.haxball.com/headless"
TOKEN_URL = "https://www.haxball.com/headlesstoken"
IS_TERMUX = "com.termux" in os.environ.get("PREFIX", "") or os.path.isdir("/data/data/com.termux")


def log(msg=""):
    print(msg, flush=True)


# =============================================================================
# 🔍 TARAYICI TESPİTİ — ne varsa onu kullan
# =============================================================================
def _is_exe(path):
    return bool(path) and os.path.isfile(path) and (sys.platform == "win32" or os.access(path, os.X_OK))


def find_browsers():
    """Bulunan tüm Chromium tabanlı tarayıcıları öncelik sırasıyla döndürür."""
    found = []

    def add(path):
        if _is_exe(path):
            real = os.path.normcase(os.path.realpath(path))
            if real not in [os.path.normcase(os.path.realpath(f)) for f in found]:
                found.append(path)

    for env_var in ("CHROME_PATH", "BROWSER_PATH", "HAXBALL_BROWSER"):
        add(os.environ.get(env_var, "").strip().strip('"'))

    if sys.platform == "win32":
        try:
            import winreg
            for exe in ("chrome.exe", "chromium.exe", "msedge.exe", "brave.exe", "vivaldi.exe"):
                subkey = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + exe
                for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                    try:
                        with winreg.OpenKey(root, subkey) as key:
                            val, _ = winreg.QueryValueEx(key, "")
                            add(val)
                    except OSError:
                        pass
        except Exception:
            pass

        bases = [os.environ.get(v) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "ProgramW6432", "LOCALAPPDATA")]
        bases += [r"C:\Program Files", r"C:\Program Files (x86)", r"D:\Program Files", r"D:\Program Files (x86)"]
        rels = [
            r"Google\Chrome\Application\chrome.exe",
            r"Google\Chrome Beta\Application\chrome.exe",
            r"Chromium\Application\chrome.exe",
            r"Microsoft\Edge\Application\msedge.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
            r"Vivaldi\Application\vivaldi.exe",
        ]
        for base in bases:
            if base:
                for rel in rels:
                    add(os.path.join(base, rel))
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            for p in sorted(glob.glob(os.path.join(local, "ms-playwright", "chromium-*", "chrome-win*", "chrome.exe")), reverse=True):
                add(p)
        for c in ("chrome", "chromium", "msedge", "brave"):
            add(shutil.which(c) or "")

    elif sys.platform == "darwin":
        for name in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser", "Vivaldi"):
            for base in ("/Applications", os.path.expanduser("~/Applications")):
                add(os.path.join(base, name + ".app", "Contents", "MacOS", name))
        for p in sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium")), reverse=True):
            add(p)

    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
              "microsoft-edge", "microsoft-edge-stable", "brave-browser", "vivaldi"):
        add(shutil.which(c) or "")
    for p in ("/data/data/com.termux/files/usr/bin/chromium-browser",
              "/data/data/com.termux/files/usr/bin/chromium",
              "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
              "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium",
              "/opt/google/chrome/chrome", "/opt/pw-browsers/chromium"):
        add(p)
    for pattern in ("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome", "/opt/pw-browsers/chromium-*/chrome-linux*/chrome"):
        for p in sorted(glob.glob(os.path.expanduser(pattern)), reverse=True):
            add(p)
    return found


# =============================================================================
# 🧹 ESKİ SÜREÇ / PROFİL TEMİZLİĞİ
# =============================================================================
def cleanup_stale():
    """Önceki çalıştırmalardan kalmış bu bota ait tarayıcıları ve profilleri temizler."""
    markers = [PROFILE_PREFIX, ".haxball_chrome_profile"]
    try:
        if sys.platform == "win32":
            ps = ("Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -and ("
                  + " -or ".join("$_.CommandLine -like '*%s*'" % m for m in markers)
                  + ") } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        elif shutil.which("pkill"):
            for m in markers:
                subprocess.run(["pkill", "-f", m], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    except Exception:
        pass
    for d in glob.glob(os.path.join(tempfile.gettempdir(), PROFILE_PREFIX + "*")):
        shutil.rmtree(d, ignore_errors=True)


# =============================================================================
# 🚀 TARAYICI BAŞLATMA
# =============================================================================
class Browser:
    def __init__(self, path, mode):
        self.path = path
        self.mode = mode
        self.proc = None
        self.port = None
        self.profile = tempfile.mkdtemp(prefix=PROFILE_PREFIX)
        self.log_path = os.path.join(self.profile, "browser_log.txt")

    def start(self, timeout=30):
        args = [
            self.path,
            "--remote-debugging-port=0",
            "--remote-allow-origins=*",
            "--user-data-dir=" + self.profile,
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-sync",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-default-apps",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
            "--disable-features=WebRtcHideLocalIpsWithMdns,Translate,CalculateNativeWinOcclusion",
            "--autoplay-policy=no-user-gesture-required",
            "--mute-audio",
            "--disable-gpu",
            "--no-sandbox",
        ]
        if self.mode == "headless-new":
            args.append("--headless=new")
        elif self.mode == "headless-old":
            args.append("--headless")
        else:  # görünür pencere, ekran dışına itilmiş
            args += ["--window-position=-32000,-32000", "--window-size=800,600"]
        args.append("about:blank")

        logf = open(self.log_path, "w", encoding="utf-8", errors="replace")
        kwargs = {"stdout": logf, "stderr": logf, "stdin": subprocess.DEVNULL}
        if sys.platform == "win32":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        self.proc = subprocess.Popen(args, **kwargs)

        # Windows'ta chrome.exe bazen başka bir süreç başlatıp 0 koduyla çıkar.
        # Bu yüzden çıkış koduna değil, DevTools portunun açılmasına bakıyoruz.
        port_file = os.path.join(self.profile, "DevToolsActivePort")
        deadline = time.time() + timeout
        exited_at = None
        while time.time() < deadline:
            if os.path.isfile(port_file):
                try:
                    with open(port_file, "r") as f:
                        first = f.readline().strip()
                    if first.isdigit():
                        port = int(first)
                        urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=2).read()
                        self.port = port
                        return True
                except Exception:
                    pass
            if self.proc.poll() is not None and exited_at is None:
                exited_at = time.time()
            if exited_at and time.time() - exited_at > 8:
                break  # süreç öldü ve kimse portu açmadı
            time.sleep(0.25)
        return False

    def log_tail(self, n=6):
        try:
            with open(self.log_path, "r", encoding="utf-8", errors="replace") as f:
                lines = [l.rstrip() for l in f if l.strip()]
            return lines[-n:]
        except Exception:
            return []

    def alive(self):
        if self.port is None:
            return False
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/json/version" % self.port, timeout=2).read()
            return True
        except Exception:
            return False

    def stop(self):
        if self.port:
            try:
                ws = CDP.connect_browser(self.port)
                ws.send("Browser.close")
                ws.close()
            except Exception:
                pass
        if self.proc:
            try:
                if sys.platform == "win32":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                else:
                    self.proc.terminate()
                    try:
                        self.proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        self.proc.kill()
            except Exception:
                pass
        time.sleep(0.5)
        shutil.rmtree(self.profile, ignore_errors=True)


def launch_any_browser(browsers):
    modes = ["headless-new", "headless-old", "window"]
    if IS_TERMUX:
        modes = ["headless-old", "headless-new"]
    for mode in modes:
        for path in browsers:
            name = os.path.basename(path)
            log("   ↳ Deneniyor: %s (%s)" % (path, mode))
            b = Browser(path, mode)
            if b.start():
                log("   ✅ Açıldı: %s [%s] (DevTools port %d)" % (name, mode, b.port))
                return b
            tail = b.log_tail()
            log("   ⚠️  %s açılamadı.%s" % (name, (" Son çıktı: " + " | ".join(tail)[-300:]) if tail else ""))
            b.stop()
    return None


# =============================================================================
# 🔌 MİNİ CDP (Chrome DevTools Protocol) İSTEMCİSİ — sadece standart kütüphane
# =============================================================================
class CDPClosed(Exception):
    pass


class CDP:
    def __init__(self, sock):
        self.sock = sock
        self.next_id = 1
        self.events = []

    @staticmethod
    def _handshake(port, path):
        s = socket.create_connection(("127.0.0.1", port), timeout=10)
        key = "dGhlIHNhbXBsZSBub25jZQ=="
        req = ("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n") % (path, port, key)
        s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = s.recv(1)
            if not chunk:
                raise CDPClosed("handshake")
            buf += chunk
        if b" 101 " not in buf.split(b"\r\n", 1)[0]:
            raise CDPClosed("handshake reddedildi: " + buf.split(b"\r\n", 1)[0].decode(errors="replace"))
        s.settimeout(None)
        return CDP(s)

    @staticmethod
    def connect_url(port, ws_url):
        return CDP._handshake(port, "/" + ws_url.split("/", 3)[3])

    @staticmethod
    def connect_browser(port):
        info = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=3).read().decode())
        return CDP.connect_url(port, info["webSocketDebuggerUrl"])

    def _recv_exact(self, n):
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise CDPClosed("bağlantı kapandı")
            data += chunk
        return data

    def _send_frame(self, payload, opcode=0x1):
        data = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        header = bytearray([0x80 | opcode])
        n = len(data)
        if n <= 125:
            header.append(0x80 | n)
        elif n <= 65535:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = os.urandom(4)
        header += mask
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def recv_message(self, timeout=None):
        """Tam bir metin mesajı döndürür; timeout'ta None."""
        self.sock.settimeout(timeout)
        try:
            parts = []
            while True:
                h = self._recv_exact(2)
                fin, opcode = h[0] & 0x80, h[0] & 0x0F
                length = h[1] & 0x7F
                if length == 126:
                    length = struct.unpack(">H", self._recv_exact(2))[0]
                elif length == 127:
                    length = struct.unpack(">Q", self._recv_exact(8))[0]
                mask = self._recv_exact(4) if h[1] & 0x80 else None
                data = self._recv_exact(length) if length else b""
                if mask:
                    data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
                if opcode == 0x8:
                    raise CDPClosed("sunucu kapattı")
                if opcode == 0x9:
                    self._send_frame(data, 0xA)
                    continue
                if opcode == 0xA:
                    continue
                parts.append(data)
                if fin:
                    return b"".join(parts).decode("utf-8", errors="replace")
                self.sock.settimeout(30)  # parçalı mesajın kalanı
        except socket.timeout:
            return None
        except OSError as e:
            raise CDPClosed(str(e))
        finally:
            try:
                self.sock.settimeout(None)
            except OSError:
                pass

    def send(self, method, params=None):
        mid = self.next_id
        self.next_id += 1
        msg = {"id": mid, "method": method}
        if params:
            msg["params"] = params
        try:
            self._send_frame(json.dumps(msg))
        except OSError as e:
            raise CDPClosed(str(e))
        return mid

    def call(self, method, params=None, timeout=60):
        mid = self.send(method, params)
        deadline = time.time() + timeout
        while time.time() < deadline:
            raw = self.recv_message(timeout=max(0.1, deadline - time.time()))
            if raw is None:
                continue
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message", str(msg["error"])))
                return msg.get("result", {})
            if "method" in msg:
                self.events.append(msg)
        raise TimeoutError(method)

    def evaluate(self, expr, timeout=60):
        res = self.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            text = d.get("exception", {}).get("description") or d.get("text", "bilinmeyen hata")
            raise RuntimeError(text)
        return res.get("result", {}).get("value")

    def close(self):
        try:
            self._send_frame(b"", 0x8)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


# =============================================================================
# 💾 AYAR + İSTATİSTİK
# =============================================================================
def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception as e:
        log("⚠️  %s okunamadı (%s), varsayılan kullanılıyor." % (os.path.basename(path), e))
        return default


def save_stats(raw_json):
    try:
        data = json.loads(raw_json)
        tmp = STATS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATS_FILE)
    except Exception as e:
        log("⚠️  İstatistik kaydedilemedi: %s" % e)


# =============================================================================
# 🔑 TOKEN
# =============================================================================
def ask_token(reason=None):
    log("\n" + "-" * 65)
    log("🔑 HAXBALL HEADLESS TOKEN GEREKİYOR" + (" (" + reason + ")" if reason else ""))
    log("-" * 65)
    log("1. Tarayıcınızda açın: " + TOKEN_URL)
    log("2. 'Ben robot değilim' onayını tamamlayıp tokeni kopyalayın.")
    log("   (Tokenler birkaç dakika içinde geçersiz olur, hemen yapıştırın!)")
    opened = False
    try:
        opened = webbrowser.open(TOKEN_URL)
    except Exception:
        pass
    if not opened and shutil.which("termux-open-url"):
        try:
            subprocess.run(["termux-open-url", TOKEN_URL], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            opened = True
        except Exception:
            pass
    if opened:
        log("🌐 (Token sayfası tarayıcınızda açıldı!)")
    while True:
        try:
            raw = input("\n👉 Tokeni yapıştırıp Enter'a basın: ")
        except (KeyboardInterrupt, EOFError):
            return None
        token = clean_token(raw)
        if token:
            return token
        log("❌ Bu bir token gibi görünmüyor (thr1.... ile başlamalı). Tekrar deneyin.")


def clean_token(raw):
    if not raw:
        return None
    t = raw.strip().strip('"').strip("'").strip()
    # "Token obtained: thr1..." gibi kopyalamaları temizle
    for part in t.replace(":", " ").split():
        if part.startswith("thr1.") or len(part) > 25:
            t = part
            break
    return t if len(t) >= 15 and " " not in t else None


# =============================================================================
# 🏟️ ODA OTURUMU
# =============================================================================
INTERESTING = ("[KY]", "Oda Linki", "Room Link")
NOISE = ("requestStorageAccess", "favicon", "ERR_BLOCKED_BY_CLIENT")


def run_room(browser, token, bot_code, config):
    """Bir oda oturumu çalıştırır. Dönüş: 'stop' | 'crash' | 'token' """
    port = browser.port
    # Sayfa hedefini bul / aç
    target = None
    for _ in range(20):
        try:
            targets = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % port, timeout=3).read().decode())
            target = next((t for t in targets if t.get("type") == "page" and "webSocketDebuggerUrl" in t), None)
            if target:
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not target:
        log("❌ Tarayıcı sekmesi bulunamadı.")
        return "crash"

    cdp = CDP.connect_url(port, target["webSocketDebuggerUrl"])
    try:
        cdp.call("Runtime.enable")
        cdp.call("Page.enable")
        try:
            cdp.call("Inspector.enable")
        except Exception:
            pass
        cdp.events.clear()
        log("🌐 HaxBall headless sayfası yükleniyor...")
        cdp.call("Page.navigate", {"url": HEADLESS_URL})

        hb_ready = False
        for _ in range(60):
            try:
                if cdp.evaluate("typeof window.HBInit", timeout=10) == "function":
                    hb_ready = True
                    break
            except RuntimeError:
                pass
            time.sleep(1)
        if not hb_ready:
            log("❌ HaxBall motoru (HBInit) 60 saniyede yüklenemedi. İnternet bağlantınızı kontrol edin.")
            return "crash"

        saved = load_json(STATS_FILE, {"stats": {}, "blacklist": []})
        prelude = "window.__KY_TOKEN = %s; window.__KY_CONFIG = %s; window.__KY_SAVED = %s;" % (
            json.dumps(token), json.dumps(config, ensure_ascii=False), json.dumps(saved, ensure_ascii=False))
        cdp.evaluate(prelude)
        log("⚡ Bot yükleniyor...")
        try:
            cdp.evaluate(bot_code, timeout=60)
        except RuntimeError as e:
            log("❌ Bot yüklenirken JavaScript hatası: %s" % e)
            return "crash"

        started = time.time()
        link = None
        warned = False
        last_health = time.time()
        while True:
            if cdp.events:
                msg = cdp.events.pop(0)
            else:
                raw = cdp.recv_message(timeout=1.0)
                msg = json.loads(raw) if raw else None

            if msg:
                method = msg.get("method")
                params = msg.get("params", {})
                if method == "Runtime.consoleAPICalled":
                    texts = [str(a.get("value", a.get("description", ""))) for a in params.get("args", [])]
                    text = " ".join(texts)
                    if text.startswith("__KY_SAVE__"):
                        save_stats(text[len("__KY_SAVE__"):])
                    elif text.startswith("[KY] ROOM_LINK "):
                        link = text.split(" ", 2)[2]
                        log("\n" + "=" * 65)
                        log("🚀 🥩 KÖFTECİ YUSUF ARENA YAYINDA!")
                        log("🔗 Oda Linki: " + link)
                        log("Odanın açık kalması için bu pencereyi KAPATMAYIN. Durdurmak: CTRL + C")
                        log("=" * 65 + "\n")
                    elif any(n in text for n in NOISE):
                        pass
                    elif params.get("type") in ("error", "assert"):
                        log("[HATA] " + text[:500])
                    elif params.get("type") == "warning":
                        log("[UYARI] " + text[:300])
                    elif any(k in text for k in INTERESTING):
                        log(text[:500])
                elif method == "Runtime.exceptionThrown":
                    d = params.get("exceptionDetails", {})
                    desc = d.get("exception", {}).get("description") or d.get("text", "")
                    if not any(n in desc for n in NOISE):
                        log("❌ JS İstisnası: " + desc[:500])
                elif method in ("Inspector.targetCrashed", "Inspector.detached"):
                    log("💥 Tarayıcı sekmesi çöktü!")
                    return "crash"

            now = time.time()
            if not link and not warned and now - started > 45:
                warned = True
                log("\n⚠️  45 saniyedir oda linki gelmedi. Token geçersiz ya da süresi dolmuş olabilir.")
                return "token"
            if now - last_health > 15:
                last_health = now
                try:
                    ok = cdp.evaluate("!!window.__KY_ROOM", timeout=10)
                    if not ok:
                        log("⚠️  Sayfa yenilenmiş, bot kaybolmuş.")
                        return "crash"
                except (TimeoutError, RuntimeError):
                    log("⚠️  Sayfa yanıt vermiyor.")
                    return "crash"
    finally:
        # kapanmadan önce son istatistikleri al
        try:
            data = cdp.evaluate("window.__KY_SAVE_NOW ? window.__KY_SAVE_NOW() : null", timeout=3)
            if data:
                save_stats(data)
        except BaseException:
            pass
        cdp.close()


def main():
    log("=" * 65)
    log("🥩 KÖFTECİ YUSUF ARENA - %100 DANA ETİ GARANTİLİ HOST 🥩")
    log("=" * 65)

    if not os.path.isfile(BOT_FILE):
        log("❌ bot_script.js bulunamadı! Dosyaların hepsini aynı klasörde tutun: " + SCRIPT_DIR)
        return 1
    with open(BOT_FILE, "r", encoding="utf-8") as f:
        bot_code = f.read()
    config = load_json(CONFIG_FILE, {})
    if config:
        log("⚙️  config.json yüklendi.")

    browsers = find_browsers()
    if not browsers:
        log("\n❌ HATA: Hiçbir Chromium tabanlı tarayıcı bulunamadı! (Chrome / Chromium / Edge / Brave)")
        if sys.platform == "win32":
            log("💡 Google Chrome veya Microsoft Edge kurun ya da yolu elle verin:")
            log('   set CHROME_PATH=C:\\Yol\\chrome.exe')
        elif IS_TERMUX:
            log("💡 Termux: pkg install x11-repo && pkg install chromium")
        else:
            log("💡 Ubuntu/Debian: sudo apt install chromium   |   Arch: sudo pacman -S chromium")
        return 1
    log("🔍 Bulunan tarayıcılar:")
    for b in browsers:
        log("   • " + b)

    token = None
    if len(sys.argv) > 1:
        token = clean_token(" ".join(sys.argv[1:]))
    if not token and os.environ.get("HAXBALL_TOKEN"):
        token = clean_token(os.environ["HAXBALL_TOKEN"])
    if not token:
        token = ask_token()
        if not token:
            log("İptal edildi.")
            return 1
    log("✅ Token alındı: %s..." % token[:16])

    log("\n🧹 Eski oturumlar temizleniyor...")
    cleanup_stale()

    browser = None
    crashes = 0
    try:
        while True:
            if browser is None or not browser.alive():
                if browser:
                    browser.stop()
                log("\n[1/2] Tarayıcı arka planda başlatılıyor...")
                browser = launch_any_browser(browsers)
                if not browser:
                    log("\n❌ Hiçbir tarayıcı başlatılamadı!")
                    log("💡 Çözüm önerileri:")
                    log("   - Tüm Chrome pencerelerini kapatıp tekrar deneyin.")
                    log("   - Antivirüs tarayıcıyı engelliyor olabilir.")
                    log("   - CHROME_PATH ortam değişkeniyle başka bir tarayıcı gösterin.")
                    return 1
            log("[2/2] Oda kuruluyor...")
            try:
                result = run_room(browser, token, bot_code, config)
            except CDPClosed:
                result = "crash"
            except Exception as e:
                log("❌ Beklenmeyen hata: %r" % e)
                result = "crash"

            if result == "token":
                token = ask_token("eskisi çalışmadı")
                if not token:
                    return 1
                continue
            if result == "crash":
                crashes += 1
                if crashes > 5:
                    log("❌ Çok fazla çökme oldu, kapatılıyor.")
                    return 1
                log("🔁 Yeniden başlatılıyor (%d/5)... Not: aynı token tekrar kullanılamazsa yeni token istenecek." % crashes)
                if browser:
                    browser.stop()
                browser = None
                time.sleep(2)
                continue
            return 0
    except KeyboardInterrupt:
        log("\n🛑 Sunucu kapatılıyor...")
        return 0
    finally:
        if browser:
            browser.stop()
        log("Kapatıldı. İstatistikler: " + STATS_FILE)


if __name__ == "__main__":
    sys.exit(main() or 0)
