from dataclasses import dataclass, field
from enum import Enum
import uuid, datetime, json


class DeviceID(str, Enum):
    LAPTOP        = "laptop"
    JETSON_ROVER  = "jetson_rover"
    JETSON_MAPPER = "jetson_mapper"
    BROADCAST     = "broadcast"


class MessageType(str, Enum):
    REGISTER  = "register"
    COMMAND   = "command"
    ACK       = "ack"
    TELEMETRY = "telemetry"
    DATA      = "data"
    ERROR     = "error"


@dataclass
class Message:
    from_id:   str
    to:        str
    type:      str
    payload:   dict
    id:        str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    )

    def to_json(self) -> str:
        return json.dumps({
            "id":        self.id,
            "from":      self.from_id,
            "to":        self.to,
            "type":      self.type,
            "payload":   self.payload,
            "timestamp": self.timestamp,
        })

    @staticmethod
    def from_json(raw: str) -> "Message":
        d = json.loads(raw)
        return Message(
            from_id=d["from"], to=d["to"], type=d["type"],
            payload=d["payload"], id=d["id"], timestamp=d["timestamp"],
        )
