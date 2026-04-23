# hera-comms

Unified communication protocol for the METSAnauts HERA rover. The laptop acts as a central WebSocket broker and monitoring UI; both Jetsons connect to it as clients.

## Architecture

```
Browser ↔ Flask UI (port 5000)
           ↕
     WebSocket Broker (port 8765)
      ↙              ↘
jetson_rover      jetson_mapper
(comm_agent)      (comm_agent)
```

## Setup

### On the laptop

```bash
pip install -r laptop/requirements.txt
python laptop/broker_server.py
# Open http://localhost:5000
```

### On each Jetson

1. Clone this repo and RoverSystemV2:
   ```bash
   git clone https://github.com/rhs-metsanauts/hera-comms
   git clone https://github.com/skandacode/RoverSystemV2
   ```

2. Edit `config.yaml`:
   - Set `laptop_ip` to the laptop's IP on your LAN
   - Set `device_id` to `jetson_rover` OR `jetson_mapper`
   - Set `rover_system_path` to the path where RoverSystemV2 was cloned

3. Install and run:
   ```bash
   pip install -r jetson/requirements.txt
   python jetson/comm_agent.py
   ```

## config.yaml reference

| Key | Description |
|-----|-------------|
| `laptop_ip` | IP the Jetsons connect to |
| `broker_port` | WebSocket broker port (default 8765) |
| `ui_port` | Flask UI port (default 5000) |
| `device_id` | `jetson_rover` or `jetson_mapper` |
| `rover_system_path` | Absolute path to RoverSystemV2 on the Jetson |

## Message envelope

```json
{
  "id": "<uuid>",
  "from": "laptop|jetson_rover|jetson_mapper",
  "to":   "laptop|jetson_rover|jetson_mapper|broadcast",
  "type": "register|command|ack|telemetry|data|error",
  "payload": {},
  "timestamp": "<ISO8601 UTC>"
}
```

## Supported rover commands

| `action` | Extra fields | Effect |
|----------|-------------|--------|
| `drive` | `left`, `right` (-1.0–1.0) | Set motor power |
| `stop` | — | Stop motors |
| `sun_position` | — | Servos to solar panel angle |
| `regular_position` | — | Servos to drive angle |
| `bash` | `command` (string) | Run shell command, returns stdout |

## Supported mapper commands

| `action` | Effect |
|----------|--------|
| `start_mapping` | Begin ZED spatial mapping |
| `stop_mapping` | Stop mapping |
| `clear_map` | Clear accumulated map |
