from pathlib import Path
import prdemos

FIXTURE = Path(__file__).parent / "fixtures" / "small.PRdemo"


def test_read_demo_yields_messages():
    messages = list(prdemos.read(FIXTURE, limit=10))
    assert len(messages) == 10


def test_first_message_is_server_details():
    messages = list(prdemos.read(FIXTURE, limit=1))
    msg = messages[0]
    assert msg.type == "SERVER_DETAILS"
    assert msg.data["server_name"] is not None


def test_kill_message_has_typed_fields():
    kill = prdemos.KillMessage(attacker=1, victim=2, weapon="ak47")
    assert kill.type == "KILL"
    assert kill.attacker == 1
    assert kill.victim == 2
    assert kill.weapon == "ak47"
