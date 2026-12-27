"""Run from sw/ref_book with:  pytest -q -x test_trace.py      (all written for you)"""
import struct

from book import Book
from trace import bbo, trace


def header(t, locate):
    return t + struct.pack(">HH", locate, 0) + (0).to_bytes(6, "big")


def add(ref, side, shares, stock, price, locate=1):
    return header(b"A", locate) + struct.pack(">QcI8sI", ref, side, shares, stock.ljust(8), price)


def delete(ref, locate=1):
    return header(b"D", locate) + struct.pack(">Q", ref)


def test_bbo():
    b = Book()
    assert bbo(b) == (0, 0, 0, 0)
    b.add(1, True, 500, 100)
    assert bbo(b) == (500, 100, 0, 0)
    b.add(2, False, 510, 70)
    assert bbo(b) == (500, 100, 510, 70)


def test_trace_only_writes_changes():
    messages = [
        add(1, b"B", 100, b"SPY", 500),               # 1: first bid            -> a line
        add(2, b"B", 100, b"SPY", 490),               # 2: worse price          -> no line
        add(3, b"S", 70, b"SPY", 510),                # 3: first ask            -> a line
        add(4, b"B", 10, b"AAPL", 900, locate=2),     # 4: not our stock        -> no line
        delete(1),                                    # 5: 490 becomes the best -> a line
    ]
    assert list(trace(messages, {"SPY"})) == [
        (1, "SPY", 500, 100, 0, 0),
        (3, "SPY", 500, 100, 510, 70),
        (5, "SPY", 490, 100, 510, 70),
    ]
