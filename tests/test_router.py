import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from laptop.router import Router
from shared.protocol import Message
import asyncio
import json

class FakeWS:
    def __init__(self):
        self.sent = []
    async def send(self, data):
        self.sent.append(data)

def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)

def test_router_registers_device():
    router = Router()
    ws = FakeWS()
    router.register("jetson_rover", ws)
    assert "jetson_rover" in router.connected

def test_router_unregisters_device():
    router = Router()
    ws = FakeWS()
    router.register("jetson_rover", ws)
    router.unregister("jetson_rover")
    assert "jetson_rover" not in router.connected

def test_router_forwards_to_target():
    router = Router()
    ws_rover = FakeWS()
    ws_mapper = FakeWS()
    router.register("jetson_rover", ws_rover)
    router.register("jetson_mapper", ws_mapper)

    msg = Message(from_id="laptop", to="jetson_rover", type="command", payload={"action": "stop"})
    run(router.route(msg))

    assert len(ws_rover.sent) == 1
    assert len(ws_mapper.sent) == 0
    sent = json.loads(ws_rover.sent[0])
    assert sent["to"] == "jetson_rover"
    assert sent["type"] == "command"
    assert sent["payload"] == {"action": "stop"}

def test_router_broadcasts_to_all():
    router = Router()
    ws_rover = FakeWS()
    ws_mapper = FakeWS()
    router.register("jetson_rover", ws_rover)
    router.register("jetson_mapper", ws_mapper)

    msg = Message(from_id="laptop", to="broadcast", type="command", payload={})
    run(router.route(msg))

    assert len(ws_rover.sent) == 1
    assert len(ws_mapper.sent) == 1
    for ws in [ws_rover, ws_mapper]:
        sent = json.loads(ws.sent[0])
        assert sent["to"] == "broadcast"
        assert sent["type"] == "command"

def test_router_sends_error_when_target_offline():
    router = Router()
    ws_sender = FakeWS()
    router.register("jetson_mapper", ws_sender)

    msg = Message(from_id="jetson_mapper", to="jetson_rover", type="command", payload={})
    run(router.route(msg))

    assert len(ws_sender.sent) == 1
    response = json.loads(ws_sender.sent[0])
    assert response["type"] == "error"
    assert "jetson_rover" in response["payload"]["reason"]
