
import queue
import secrets
import threading
import time
import webbrowser
import subprocess
import shutil

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode, urlparse, parse_qs

import httpx


AUTH_BASE_URL = "https://auth.xenstudio.my.id"
REDIRECT_URI = "http://127.0.0.1:8765/callback"

CONNECT_TIMEOUT = 60.0
READ_TIMEOUT = 60.0
LOGIN_TIMEOUT = 180


class XenAuth:
    def __init__(self, settings):
        self.settings = settings

        self.timeout = httpx.Timeout(
            timeout=READ_TIMEOUT,
            connect=CONNECT_TIMEOUT,
            read=READ_TIMEOUT,
            write=READ_TIMEOUT,
            pool=CONNECT_TIMEOUT,
        )

        self.transport = httpx.HTTPTransport(
            retries=3
        )

    def _client(self):
        return httpx.Client(
            timeout=self.timeout,
            transport=self.transport,
            follow_redirects=True,
            headers={
                "Accept": "application/json",
                "User-Agent": "XenMusic-Terminal/1.0.0",
            },
        )

    def _open_browser(self, url):
        # Windows, Linux, macOS
        try:
            if webbrowser.open(url):
                return
        except Exception:
            pass

        # Termux
        termux_open = shutil.which("termux-open-url")

        if termux_open:
            try:
                subprocess.Popen(
                    [termux_open, url],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except OSError:
                pass

        raise RuntimeError(
            "Tidak dapat membuka browser secara otomatis. "
            "Silakan buka URL berikut secara manual:\n"
            + url
        )

    def _exchange_token(self, code):
        client_id = self.settings.get("xenauth_client_id")
        client_secret = self.settings.get("xenauth_client_secret")

        with self._client() as client:
            try:
                response = client.post(
                    f"{AUTH_BASE_URL}/oauth/token",
                    data={
                        "grant_type": "authorization_code",
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "redirect_uri": REDIRECT_URI,
                        "code": code,
                    },
                )

            except httpx.ConnectTimeout as exc:
                raise RuntimeError(
                    "TLS connection ke XenAuth timeout saat "
                    "menghubungi token endpoint. Periksa koneksi "
                    "internet atau kondisi server XenAuth."
                ) from exc

            except httpx.ConnectError as exc:
                raise RuntimeError(
                    f"Gagal terhubung ke XenAuth: {exc}"
                ) from exc

            except httpx.TimeoutException as exc:
                raise RuntimeError(
                    f"XenAuth token request timeout: {exc}"
                ) from exc

            if response.is_error:
                try:
                    detail = response.json()
                except ValueError:
                    detail = response.text[:500]

                raise RuntimeError(
                    f"Token exchange gagal: "
                    f"HTTP {response.status_code}: {detail}"
                )

            try:
                data = response.json()
            except ValueError as exc:
                raise RuntimeError(
                    "Respons token XenAuth bukan JSON yang valid."
                ) from exc

        access_token = data.get("access_token")

        if not access_token:
            raise RuntimeError(
                "XenAuth tidak mengembalikan access_token."
            )

        return data

    def _validate_user(self, access_token):
        with self._client() as client:
            try:
                response = client.get(
                    f"{AUTH_BASE_URL}/api/user",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                    },
                )

            except httpx.ConnectTimeout as exc:
                raise RuntimeError(
                    "TLS handshake timeout saat memvalidasi "
                    "akun XenAuth."
                ) from exc

            except httpx.ConnectError as exc:
                raise RuntimeError(
                    f"Gagal menghubungi endpoint akun XenAuth: {exc}"
                ) from exc

            except httpx.TimeoutException as exc:
                raise RuntimeError(
                    f"Validasi akun XenAuth timeout: {exc}"
                ) from exc

            if response.is_error:
                raise RuntimeError(
                    "Access token diterima tetapi validasi akun gagal: "
                    f"HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )

            try:
                return response.json()
            except ValueError as exc:
                raise RuntimeError(
                    "Respons akun XenAuth bukan JSON yang valid."
                ) from exc

    def login(self):
        client_id = self.settings.get("xenauth_client_id")
        client_secret = self.settings.get("xenauth_client_secret")

        if not client_id:
            raise RuntimeError(
                "XenAuth Client ID belum diisi."
            )

        if not client_secret:
            raise RuntimeError(
                "XenAuth Client Secret belum diisi."
            )

        state = secrets.token_urlsafe(32)
        callback_result = queue.Queue(maxsize=1)

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                parsed = urlparse(handler.path)

                if parsed.path != "/callback":
                    handler.send_error(404)
                    return

                params = parse_qs(parsed.query)

                result = {
                    "code": params.get("code", [None])[0],
                    "state": params.get("state", [None])[0],
                    "error": params.get("error", [None])[0],
                    "error_description": params.get(
                        "error_description",
                        [None]
                    )[0],
                }

                try:
                    callback_result.put_nowait(result)
                except queue.Full:
                    pass

                success = bool(
                    result["code"] and not result["error"]
                )

                if success:
                    body = (
                        b"<html><body style='font-family:sans-serif;"
                        b"background:#111;color:white;padding:40px'>"
                        b"<h2>XenMusic</h2>"
                        b"<p>Authorization received. "
                        b"Return to your terminal.</p>"
                        b"</body></html>"
                    )
                else:
                    body = (
                        b"<html><body style='font-family:sans-serif;"
                        b"background:#111;color:white;padding:40px'>"
                        b"<h2>XenMusic</h2>"
                        b"<p>Authorization failed. "
                        b"Return to your terminal.</p>"
                        b"</body></html>"
                    )

                handler.send_response(200)
                handler.send_header(
                    "Content-Type",
                    "text/html; charset=utf-8"
                )
                handler.send_header(
                    "Content-Length",
                    str(len(body))
                )
                handler.end_headers()
                handler.wfile.write(body)

            def log_message(self, *args):
                pass

        try:
            server = ThreadingHTTPServer(
                ("127.0.0.1", 8765),
                CallbackHandler
            )

        except OSError as exc:
            raise RuntimeError(
                "Port 8765 tidak tersedia. Tutup aplikasi lain "
                "yang menggunakan port tersebut."
            ) from exc

        server_thread = threading.Thread(
            target=server.serve_forever,
            daemon=True
        )

        server_thread.start()

        params = {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": REDIRECT_URI,
            "state": state,
        }

        scope = self.settings.get("xenauth_scopes")

        if scope:
            params["scope"] = scope

        authorize_url = (
            f"{AUTH_BASE_URL}/oauth/authorize?"
            f"{urlencode(params)}"
        )

        try:
            self._open_browser(authorize_url)

            try:
                result = callback_result.get(
                    timeout=LOGIN_TIMEOUT
                )

            except queue.Empty:
                raise RuntimeError(
                    "Login XenAuth timeout setelah 180 detik. "
                    "Silakan coba kembali."
                )

            if result["error"]:
                raise RuntimeError(
                    result["error_description"]
                    or result["error"]
                )

            returned_state = str(
                result["state"] or ""
            )

            if not secrets.compare_digest(
                returned_state,
                state
            ):
                raise RuntimeError(
                    "OAuth state tidak valid. Login dibatalkan."
                )

            code = result["code"]

            if not code:
                raise RuntimeError(
                    "Authorization code tidak ditemukan."
                )

            # Exchange authorization code.
            token_data = self._exchange_token(code)

            access_token = token_data["access_token"]

            # Validate account.
            user_data = self._validate_user(
                access_token
            )

            # Save tokens locally.
            self.settings.update(
                listener_token=access_token,
                xenauth_refresh_token=(
                    token_data.get("refresh_token") or ""
                ),
                xenauth_token_type=(
                    token_data.get("token_type") or "Bearer"
                ),
            )

            return user_data

        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=2)

    def logout(self):
        self.settings.clear_xenauth()
