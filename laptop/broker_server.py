"""
Laptop-side broker: asyncio WebSocket server (port 8765) + Flask UI (port 5000).
All messages routed through here; every message pushed to browser via SSE.
"""
import asyncio
import json
import queue
import threading
import sys
import os

import websockets
import yaml
from flask import Flask, Response, render_template, request, jsonify

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.protocol import Message, MessageType
from laptop.router import Router

# ── Config ────────────────────────────────────────────────────────────────────
with open(os.path.join(os.path.dirname(__file__), "..", "config.yaml")) as f:
    CONFIG = yaml.safe_load(f)

BROKER_PORT = CONFIG["broker_port"]
UI_PORT     = CONFIG["ui_port"]

# ── Shared state ──────────────────────────────────────────────────────────────
router    = Router()
sse_queue: queue.Queue = queue.Queue()
_loop: asyncio.AbstractEventLoop = None   # set at startup

# ── Broker logic ──────────────────────────────────────────────────────────────
def _log(msg: Message) -> None:
    while sse_queue.qsize() >= 500:
        try:
            sse_queue.get_nowait()  # drop oldest to make room
        except queue.Empty:
            break
    sse_queue.put_nowait(msg.to_json())


async def _handle_client(websocket) -> None:
    device_id = None
    try:
        raw = await websocket.recv()
        msg = Message.from_json(raw)
        if msg.type != MessageType.REGISTER:
            await websocket.close()
            return
        device_id = msg.from_id
        router.register(device_id, websocket)
        _log(msg)

        async for raw in websocket:
            try:
                msg = Message.from_json(raw)
                _log(msg)
                await router.route(msg)
            except Exception:
                pass  # malformed JSON: log nothing, keep connection alive
    finally:
        if device_id:
            router.unregister(device_id)
            offline_msg = Message(
                from_id="laptop", to="broadcast", type="telemetry",
                payload={"event": "device_offline", "device_id": device_id},
            )
            _log(offline_msg)


async def _run_broker() -> None:
    async with websockets.serve(_handle_client, "0.0.0.0", BROKER_PORT):
        await asyncio.Future()  # run forever


# ── Flask UI ──────────────────────────────────────────────────────────────────
app = Flask(__name__, template_folder="templates")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/stream")
def stream():
    def generate():
        while True:
            try:
                data = sse_queue.get(timeout=15)
                yield f"data: {data}\n\n"
            except queue.Empty:
                yield ": keepalive\n\n"
    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/devices")
def devices():
    return jsonify(list(router.connected.keys()))


@app.route("/send", methods=["POST"])
def send():
    if _loop is None:
        return jsonify({"status": "error", "reason": "broker not ready"}), 503
    body = request.get_json(force=True)
    msg = Message(
        from_id="laptop",
        to=body["to"],
        type=body.get("type", "command"),
        payload=body.get("payload", {}),
    )
    _log(msg)
    asyncio.run_coroutine_threadsafe(router.route(msg), _loop)
    return jsonify({"status": "sent", "id": msg.id})


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    _loop = asyncio.new_event_loop()

    def run_asyncio():
        asyncio.set_event_loop(_loop)
        _loop.run_until_complete(_run_broker())

    t = threading.Thread(target=run_asyncio, daemon=True)
    t.start()

    print(f"Broker listening on ws://0.0.0.0:{BROKER_PORT}")
    print(f"UI at http://localhost:{UI_PORT}")
    app.run(host="0.0.0.0", port=UI_PORT, threaded=True)
