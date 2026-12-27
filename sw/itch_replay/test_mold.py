"""Run from sw/itch_replay with:  pytest -q -x      (all written for you)"""
from mold import pack, unpack, group


def test_pack_one_message():
    # header (20 bytes), then the length 3, then the message
    assert pack(7, [b"abc"]) == b"FPGAITCH01" + bytes([0, 0, 0, 0, 0, 0, 0, 7, 0, 1]) + b"\x00\x03abc"


def test_unpack_reverses_pack():
    msgs = [b"A" * 36, b"D" * 19, b"X" * 23]      # different sizes, on purpose
    assert unpack(pack(42, msgs)) == (42, msgs)


def test_group_splits_big_lists():
    msgs = [b"A" * 36] * 100
    batches = list(group(msgs))
    assert sum(batches, []) == msgs               # nothing lost
    assert all(len(pack(1, b)) <= 1400 for b in batches)
