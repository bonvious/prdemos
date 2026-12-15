from pathlib import Path

import prdemos as prd

FIXTURE = Path(__file__).parent / "fixtures" / "small.PRdemo"


def test_read_demo_yields_messages():
    messages = list(prd.read(FIXTURE, limit=10))
    assert len(messages) == 10


def test_first_message_is_server_details():
    messages = list(prd.read(FIXTURE, limit=1))
    msg = messages[0]
    assert isinstance(msg, prd.ServerDetails)
    assert msg.server_name is not None


def test_kill_message():
    kill = prd.Kill(attacker=1, victim=2, weapon="ak47")
    assert kill.attacker == 1
    assert kill.victim == 2
    assert kill.weapon == "ak47"


def test_revive_message():
    revive = prd.Revive(medic=3, patient=7)
    assert revive.medic == 3
    assert revive.patient == 7
