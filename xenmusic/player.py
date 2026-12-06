import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time


class AudioPlayer:
    """MPV player with authenticated HTTP streaming and IPC controls."""

    def __init__(self, executable="mpv"):
        self.executable = executable
        self.process = None
        self.current = None
        self.ipc_path = None
        self.ipc_socket = None
        self._ipc_lock = threading.Lock()
        self._paused = False

    @property
    def available(self):
        return shutil.which(self.executable) is not None

    @property
    def playing(self):
        return (
            self.process is not None
            and self.process.poll() is None
        )

    def play(self, url, title="", headers=None):
        self.stop()

        if not self.available:
            raise RuntimeError(
                "MPV tidak ditemukan. Install MPV dan pastikan tersedia di PATH."
            )

        command = [
            self.executable,
            "--no-video",
            "--really-quiet",
            "--force-window=no",
            "--input-terminal=no",
        ]

        self.ipc_path = None

        if os.name != "nt" and hasattr(socket, "AF_UNIX"):
            self.ipc_path = os.path.join(
                tempfile.gettempdir(),
                f"xenmusic-mpv-{os.getpid()}.sock"
            )

            try:
                os.unlink(self.ipc_path)
            except OSError:
                pass

            command.append(
                f"--input-ipc-server={self.ipc_path}"
            )

        if headers:
            allowed = {
                "x-api-key",
                "authorization",
                "accept",
                "user-agent",
            }

            pairs = [
                f"{key}: {value}"
                for key, value in headers.items()
                if key.lower() in allowed and value
            ]

            if pairs:
                command.append(
                    "--http-header-fields=" + ",".join(pairs)
                )

        command.append(url)

        kwargs = {}

        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        self.process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **kwargs
        )

        self.current = title
        self._paused = False

        if self.ipc_path:
            self._connect_ipc()

    def _connect_ipc(self):
        for _ in range(30):
            if not self.playing or not self.ipc_path:
                return

            try:
                client = socket.socket(
                    socket.AF_UNIX,
                    socket.SOCK_STREAM
                )

                client.connect(self.ipc_path)
                client.settimeout(2.0)

                self.ipc_socket = client
                return

            except OSError:
                time.sleep(0.1)

    def _command(self, command):
        if not self.ipc_socket:
            raise RuntimeError(
                "MPV IPC belum tersedia pada sistem ini."
            )

        payload = (
            json.dumps({"command": command}) + "\n"
        )

        with self._ipc_lock:
            self.ipc_socket.sendall(
                payload.encode("utf-8")
            )

    def toggle_pause(self):
        if not self.playing:
            raise RuntimeError("Tidak ada lagu yang sedang diputar.")

        self._command(["cycle", "pause"])

        self._paused = not self._paused

        return self._paused

    def stop(self):
        if self.ipc_socket:
            try:
                self._command(["quit"])
            except (OSError, RuntimeError):
                pass

            try:
                self.ipc_socket.close()
            except OSError:
                pass

            self.ipc_socket = None

        if self.process and self.process.poll() is None:
            self.process.terminate()

            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()

        self.process = None
        self.current = None
        self._paused = False

        if self.ipc_path:
            try:
                os.unlink(self.ipc_path)
            except OSError:
                pass

            self.ipc_path = None