import struct
from parser import parse, AddOrder

def make_header(t: bytes, locate=1, ts=123456789):
    return t + struct.pack(">HH", locate, 0) + ts.to_bytes(6, "big")

def test_add_order():
    m = make_header(b"A") + struct.pack(">QcI8sI", 42, b"B", 100, b"AAPL    ", 1234500)
    msg = parse(m)
    assert msg == AddOrder(locate=1, ts=123456789, ref=42, is_buy=True,
                           shares=100, stock="AAPL", price=1234500)

def test_unknown_type_is_ignored():
    assert parse(make_header(b"S") + b"O") is None

# TODO: one test per type you add (E, C, X, D, U)