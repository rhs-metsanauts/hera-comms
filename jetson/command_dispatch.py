import subprocess


def handle_rover_command(payload: dict, rover) -> dict:
    action = payload.get("action")
    try:
        if action == "drive":
            rover.drive_instant(payload["left"], payload["right"])
        elif action == "stop":
            rover.stop()
        elif action == "sun_position":
            rover.toSunPosition()
        elif action == "regular_position":
            rover.toRegularPosition()
        elif action == "bash":
            result = subprocess.run(
                payload["command"], shell=True, capture_output=True, timeout=30
            )
            return {"status": "ok", "stdout": result.stdout.decode(), "returncode": result.returncode}
        else:
            return {"status": "error", "reason": f"unknown action '{action}'"}
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}


def handle_mapper_command(payload: dict, mapper) -> dict:
    action = payload.get("action")
    try:
        if action == "start_mapping":
            mapper.start()
        elif action == "stop_mapping":
            mapper.stop()
        elif action == "clear_map":
            mapper.clear()
        else:
            return {"status": "error", "reason": f"unknown action '{action}'"}
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}
