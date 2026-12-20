import zlib
from pathlib import Path

import pytest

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


def test_read_crashed_round_yields_whole_messages_then_raises(tmp_path):
    # A crashed round: an intact zlib stream whose data ends mid-message.
    data = zlib.decompress(FIXTURE.read_bytes())
    demo = tmp_path / "crashed.PRdemo"
    demo.write_bytes(zlib.compress(data[:-5]))
    intact = list(prd.parse(data))
    read = []
    with pytest.raises(prd.DemoError, match="mid-message"):
        read.extend(prd.read(demo))
    assert read == intact[:-1]


def test_read_cut_off_file_yields_whole_messages_then_raises(tmp_path):
    raw = FIXTURE.read_bytes()
    demo = tmp_path / "cut.PRdemo"
    demo.write_bytes(raw[: len(raw) // 2])
    intact = list(prd.read(FIXTURE))
    read = []
    with pytest.raises(prd.DemoError, match="cut off"):
        read.extend(prd.read(demo))
    assert 0 < len(read) < len(intact)
    assert read == intact[: len(read)]


def test_kill_message():
    kill = prd.Kill(attacker=1, victim=2, weapon="ak47")
    assert kill.attacker == 1
    assert kill.victim == 2
    assert kill.weapon == "ak47"


def test_revive_message():
    revive = prd.Revive(medic=3, patient=7)
    assert revive.medic == 3
    assert revive.patient == 7
