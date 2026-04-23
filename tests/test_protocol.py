import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.protocol import Message, DeviceID, MessageType
import json

def test_message_to_json_contains_required_fields():
    msg = Message(from_id="laptop", to="jetson_rover", type="command", payload={"action": "stop"})
    data = json.loads(msg.to_json())
    assert data["from"] == "laptop"
    assert data["to"] == "jetson_rover"
    assert data["type"] == "command"
    assert data["payload"] == {"action": "stop"}
    assert "id" in data
    assert "timestamp" in data

def test_message_roundtrip():
    original = Message(from_id="jetson_rover", to="laptop", type="ack", payload={"result": "ok"})
    restored = Message.from_json(original.to_json())
    assert restored.from_id == original.from_id
    assert restored.to == original.to
    assert restored.type == original.type
    assert restored.payload == original.payload
    assert restored.id == original.id

def test_device_id_values():
    assert DeviceID.LAPTOP == "laptop"
    assert DeviceID.JETSON_ROVER == "jetson_rover"
    assert DeviceID.JETSON_MAPPER == "jetson_mapper"
    assert DeviceID.BROADCAST == "broadcast"

def test_message_type_values():
    assert MessageType.REGISTER == "register"
    assert MessageType.COMMAND == "command"
    assert MessageType.ACK == "ack"
    assert MessageType.ERROR == "error"
