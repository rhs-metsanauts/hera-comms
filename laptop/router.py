from shared.protocol import Message


class Router:
    def __init__(self):
        self.connected: dict = {}  # device_id -> websocket

    def register(self, device_id: str, ws) -> None:
        self.connected[device_id] = ws

    def unregister(self, device_id: str) -> None:
        self.connected.pop(device_id, None)

    async def route(self, msg: Message) -> None:
        if msg.to == "broadcast":
            for ws in list(self.connected.values()):
                await ws.send(msg.to_json())
        elif msg.to in self.connected:
            await self.connected[msg.to].send(msg.to_json())
        elif msg.from_id in self.connected:
            err = Message(
                from_id="laptop",
                to=msg.from_id,
                type="error",
                payload={"reason": f"device '{msg.to}' not connected"},
            )
            await self.connected[msg.from_id].send(err.to_json())
