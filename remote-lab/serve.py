"""Single-seat gateway for the dedicated Qt display."""

import asyncio
from contextlib import suppress
from dataclasses import dataclass
import os
from pathlib import Path
import secrets
import signal
import socket
from tempfile import TemporaryDirectory
from time import monotonic

from aiohttp import WSMsgType, web

PORT = int(os.environ.get("PORT", "6080"))
ORIGIN = (os.environ.get("MODELER_ORIGIN") or os.environ.get("RENDER_EXTERNAL_URL") or f"http://127.0.0.1:{PORT}").rstrip("/")
VIEWER = Path("/opt/modeler/viewer")
NOVNC = Path("/usr/share/novnc")
SESSION_SECONDS = 180
MAX_FRAME_BYTES = 24 * 1024 * 1024


@dataclass
class Session:
    token: str
    storage: TemporaryDirectory
    worker: asyncio.subprocess.Process
    expires: float
    port: int
    connected: bool = False


class Broker:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.session = None

    def authorized(self, token):
        session = self.session
        if not session or monotonic() >= session.expires or not token.isascii() or not secrets.compare_digest(token, session.token):
            raise web.HTTPForbidden()
        return session

    async def start(self, request):
        verify_origin(request)
        async with self.lock:
            if self.session:
                raise web.HTTPConflict(text="The modeler is in use.")
            storage = TemporaryDirectory(prefix="modeler-", dir="/session")
            try:
                with socket.socket() as address:
                    address.bind(("127.0.0.1", 0))
                    port = address.getsockname()[1]
                worker = await asyncio.create_subprocess_exec(
                    "/bin/sh", "/opt/modeler/start.sh", "--session", start_new_session=True,
                    env={**os.environ, "HOME": storage.name, "MODELER_SESSION_DIR": storage.name,
                         "MODELER_PUBLIC_SESSION": "1", "MODELER_VNC_PORT": str(port)},
                )
            except BaseException:
                storage.cleanup()
                raise
            token = secrets.token_urlsafe(32)
            session = Session(token, storage, worker, monotonic() + SESSION_SECONDS, port)
            self.session = session
            asyncio.create_task(self.expire(session))
        return web.json_response({"token": token, "seconds": SESSION_SECONDS}, status=201, headers={"Cache-Control": "no-store"})

    async def expire(self, session):
        await asyncio.sleep(max(0.0, session.expires - monotonic()))
        await self.close_session(session)

    async def close_session(self, session):
        async with self.lock:
            if self.session is not session:
                return
            with suppress(ProcessLookupError):
                os.killpg(session.worker.pid, signal.SIGTERM)
            try:
                await asyncio.wait_for(session.worker.wait(), 3)
            except TimeoutError:
                with suppress(ProcessLookupError):
                    os.killpg(session.worker.pid, signal.SIGKILL)
                await session.worker.wait()
            session.storage.cleanup()
            self.session = None

    async def end(self, request):
        verify_origin(request)
        await self.close_session(self.authorized(request.headers.get("Authorization", "").removeprefix("Bearer ")))
        return web.Response(status=204)

    async def download(self, request):
        session = self.authorized(request.headers.get("Authorization", "").removeprefix("Bearer "))
        file = Path(session.storage.name, "input.json")
        try:
            payload = file.read_bytes()
        except FileNotFoundError:
            raise web.HTTPNotFound()
        return web.Response(body=payload, content_type="application/json", headers={
            "Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="malha.json"',
        })

    async def display(self, request):
        verify_origin(request)
        protocols = request.headers.get("Sec-WebSocket-Protocol", "").split(",")
        token = next((item.strip()[8:] for item in protocols if item.strip().startswith("modeler.")), "")
        session = self.authorized(token)
        if session.connected:
            raise web.HTTPConflict()
        session.connected = True
        writer = None
        try:
            async with asyncio.timeout(20):
                while True:
                    try:
                        reader, writer = await asyncio.open_connection("127.0.0.1", session.port)
                        break
                    except OSError:
                        if session.worker.returncode is not None:
                            raise web.HTTPServiceUnavailable(text="The Qt window did not start.")
                        await asyncio.sleep(0.15)
            socket = web.WebSocketResponse(protocols=("binary",), max_msg_size=16384, heartbeat=25)
            await socket.prepare(request)

            async def deliver_frames():
                sent = 0
                while chunk := await reader.read(65536):
                    sent += len(chunk)
                    if sent > MAX_FRAME_BYTES:
                        break
                    await socket.send_bytes(chunk)
                await socket.close()

            incoming = asyncio.create_task(deliver_frames())
            try:
                async for message in socket:
                    if message.type == WSMsgType.BINARY:
                        writer.write(message.data)
                        await writer.drain()
                    else:
                        break
            finally:
                incoming.cancel()
                with suppress(asyncio.CancelledError, ConnectionError):
                    await incoming
                await socket.close()
            return socket
        except TimeoutError:
            raise web.HTTPServiceUnavailable(text="The Qt window did not start.")
        finally:
            session.connected = False
            if writer:
                writer.close()
                with suppress(ConnectionError):
                    await writer.wait_closed()
            await self.close_session(session)


def verify_origin(request):
    if request.headers.get("Origin") != ORIGIN:
        raise web.HTTPForbidden()


@web.middleware
async def headers(request, handler):
    response = await handler(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
        "connect-src 'self' " + ORIGIN.replace("https:", "wss:").replace("http:", "ws:") + "; "
        "frame-ancestors 'self' https://davidlopes99.github.io; object-src 'none'; base-uri 'none'"
    )
    return response


def make_application():
    broker = Broker()
    app = web.Application(client_max_size=4096, middlewares=[headers])
    app.router.add_get("/", lambda request: web.FileResponse(VIEWER / "index.html"))
    app.router.add_get("/healthz", lambda request: web.Response(text="ok"))
    app.router.add_static("/viewer", VIEWER)
    app.router.add_static("/core", NOVNC / "core")
    app.router.add_static("/vendor", NOVNC / "vendor")
    app.router.add_get("/notices/novnc", lambda request: web.FileResponse(Path("/usr/share/doc/novnc/copyright")))
    app.router.add_post("/session/start", broker.start)
    app.router.add_post("/session/end", broker.end)
    app.router.add_get("/session/export", broker.download)
    app.router.add_get("/display", broker.display)

    async def cleanup(_app):
        if broker.session:
            await broker.close_session(broker.session)

    app.on_shutdown.append(cleanup)
    return app


if __name__ == "__main__":
    web.run_app(make_application(), host="0.0.0.0", port=PORT, access_log=None)
