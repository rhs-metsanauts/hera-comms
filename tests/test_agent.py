import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from jetson.command_dispatch import handle_rover_command, handle_mapper_command


class FakeRover:
    def __init__(self):
        self.calls = []
    def drive_instant(self, left, right):
        self.calls.append(("drive_instant", left, right))
    def stop(self):
        self.calls.append(("stop",))
    def toSunPosition(self):
        self.calls.append(("toSunPosition",))
    def toRegularPosition(self):
        self.calls.append(("toRegularPosition",))


class FakeMapper:
    def __init__(self):
        self.calls = []
    def start(self):
        self.calls.append("start")
    def stop(self):
        self.calls.append("stop")
    def clear(self):
        self.calls.append("clear")


def test_rover_drive():
    rover = FakeRover()
    result = handle_rover_command({"action": "drive", "left": 0.5, "right": -0.3}, rover)
    assert ("drive_instant", 0.5, -0.3) in rover.calls
    assert result["status"] == "ok"

def test_rover_stop():
    rover = FakeRover()
    handle_rover_command({"action": "stop"}, rover)
    assert ("stop",) in rover.calls

def test_rover_sun_position():
    rover = FakeRover()
    handle_rover_command({"action": "sun_position"}, rover)
    assert ("toSunPosition",) in rover.calls

def test_rover_regular_position():
    rover = FakeRover()
    handle_rover_command({"action": "regular_position"}, rover)
    assert ("toRegularPosition",) in rover.calls

def test_rover_unknown_action_returns_error():
    rover = FakeRover()
    result = handle_rover_command({"action": "fly"}, rover)
    assert result["status"] == "error"

def test_mapper_start():
    mapper = FakeMapper()
    result = handle_mapper_command({"action": "start_mapping"}, mapper)
    assert "start" in mapper.calls
    assert result["status"] == "ok"

def test_mapper_stop():
    mapper = FakeMapper()
    handle_mapper_command({"action": "stop_mapping"}, mapper)
    assert "stop" in mapper.calls

def test_mapper_clear():
    mapper = FakeMapper()
    handle_mapper_command({"action": "clear_map"}, mapper)
    assert "clear" in mapper.calls

def test_mapper_unknown_action_returns_error():
    mapper = FakeMapper()
    result = handle_mapper_command({"action": "warp"}, mapper)
    assert result["status"] == "error"
