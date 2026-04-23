"""
Jetson communication agent.
Connects to the laptop WebSocket broker, registers, receives commands, sends acks.
Run on each Jetson: set device_id in config.yaml (jetson_rover or jetson_mapper).
"""
import asyncio
import os
import sys
import time
import threading
import yaml
import websockets

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.protocol import Message, MessageType

# ── Config ─────────────────────────────────────────────────────────────────
_cfg_path = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
with open(_cfg_path) as f:
    CONFIG = yaml.safe_load(f)

DEVICE_ID   = CONFIG["device_id"]
LAPTOP_IP   = CONFIG["laptop_ip"]
BROKER_PORT = CONFIG["broker_port"]
BROKER_URI  = f"ws://{LAPTOP_IP}:{BROKER_PORT}"

# ── Hardware init ───────────────────────────────────────────────────────────
rover  = None
mapper = None

def _init_hardware():
    global rover, mapper
    rover_sys = CONFIG.get("rover_system_path", "")
    if rover_sys:
        sys.path.insert(0, rover_sys)

    if DEVICE_ID == "jetson_rover":
        try:
            from robot_jetson import make_rover  # noqa: F401
            rover = make_rover()
            print("Rover hardware initialised")
        except Exception as e:
            print(f"[WARN] Could not init rover hardware: {e} — running without hardware")
    elif DEVICE_ID == "jetson_mapper":
        try:
            from jetson_mapper import Mapper  # noqa: F401
            mapper = Mapper()
            print("Mapper hardware initialised")
        except Exception as e:
            print(f"[WARN] Could not init mapper hardware: {e} — running without hardware")

# ── Command dispatch ────────────────────────────────────────────────────────
from jetson.command_dispatch import handle_rover_command, handle_mapper_command

def _dispatch(payload: dict) -> dict:
    if DEVICE_ID == "jetson_rover":
        return handle_rover_command(payload, rover)
    elif DEVICE_ID == "jetson_mapper":
        return handle_mapper_command(payload, mapper)
    return {"status": "error", "reason": "unknown device_id"}

# ── Watchdog (rover only) ───────────────────────────────────────────────────
_last_command_time = time.monotonic()
_WATCHDOG_TIMEOUT  = 0.5  # seconds

def _watchdog_loop():
    while True:
        if DEVICE_ID == "jetson_rover" and rover is not None:
            if time.monotonic() - _last_command_time > _WATCHDOG_TIMEOUT:
                try:
                    rover.stop()
                except Exception:
                    pass
        time.sleep(0.1)

# ── Main WebSocket loop ─────────────────────────────────────────────────────
async def _run():
    global _last_command_time
    backoff = 1
    while True:
        try:
            async with websockets.connect(BROKER_URI) as ws:
                backoff = 1
                reg = Message(from_id=DEVICE_ID, to="laptop", type=MessageType.REGISTER,
                              payload={"device_id": DEVICE_ID})
                await ws.send(reg.to_json())
                print(f"[{DEVICE_ID}] Registered with broker at {BROKER_URI}")

                async for raw in ws:
                    msg = Message.from_json(raw)
                    if msg.type == MessageType.COMMAND:
                        _last_command_time = time.monotonic()
                        result = _dispatch(msg.payload)
                        ack = Message(from_id=DEVICE_ID, to="laptop", type=MessageType.ACK,
                                      payload={"command_id": msg.id, **result})
                        await ws.send(ack.to_json())

        except (websockets.ConnectionClosed, OSError) as e:
            print(f"[{DEVICE_ID}] Disconnected ({e}), retrying in {backoff}s…")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30)


if __name__ == "__main__":
    _init_hardware()
    if DEVICE_ID == "jetson_rover":
        wt = threading.Thread(target=_watchdog_loop, daemon=True)
        wt.start()
    asyncio.run(_run())
