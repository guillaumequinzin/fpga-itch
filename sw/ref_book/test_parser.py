"""Run from sw/ref_book with:  pytest -q

The trick: build a fake message with struct.pack (the reverse of unpack),
parse it, and check you get the same values back.

To finish a test: delete its @todo line, then write the body.
"""
import struct

import pytest

from parser import (parse, AddOrder, Delete, Cancel, Executed, Replace, ExecutedWithPrice)


todo = pytest.mark.skip(reason="TODO")


def make_header(t: bytes, locate=1, ts=123456789):
    """The 11 bytes that every message starts with."""
    return t + struct.pack(">HH", locate, 0) + ts.to_bytes(6, "big")


def test_add_order():            # (done, use it as your model)
    m = make_header(b"A") + struct.pack(">QcI8sI", 42, b"B", 100, b"AAPL    ", 1234500)
    msg = parse(m)
    assert msg == AddOrder(locate=1, ts=123456789, ref=42, is_buy=True,
                           shares=100, stock="AAPL", price=1234500)


def test_unknown_type_is_ignored():
    assert parse(make_header(b"S") + b"O") is None



def test_add_order_with_mpid():
    m = make_header(b"F") + struct.pack(">QcI8sI", 42, b"S", 100, b"AAPL    ", 1234500)+ b"NSDQ"
    assert len(m) == 40
    msg = parse(m)
    assert msg == AddOrder(locate=1, ts=123456789, ref=42, is_buy=False,
                               shares=100, stock="AAPL", price=1234500)
    # Hint: copy test_add_order, use b"F", make it a sell (b"S"), and add 4 more
    #       bytes at the end for the attribution, e.g. b"NSDQ". is_buy should be False.
    ...



def test_delete():
    m = make_header(b"D") + struct.pack(">Q", 42)
    assert len(m) == 19
    msg = parse(m)
    assert msg == Delete(locate=1, ts=123456789, ref=42)
    # Hint: header + one packed ref. Also check len(m) == 19, the size in the spec.
    ...



def test_cancel():
    m = make_header(b"X") + struct.pack(">QI", 42, 100)
    assert len(m) == 23
    msg = parse(m)
    assert msg == Cancel(locate=1, ts=123456789, ref=42, shares=100)
    # Hint: header + packed ref + packed shares. Also check len
    # Hint: len(m) should be 23.
    ...



def test_executed():
    m = make_header(b"E") + struct.pack(">QIQ", 42, 100, 1234567890123456789)
    assert len(m) == 31
    msg = parse(m)
    assert msg == Executed(locate=1, ts=123456789, ref=42, shares=100, match_nbr=1234567890123456789)

    # Hint: len(m) should be 31.
    ...



def test_replace():
    m = make_header(b"U") + struct.pack(">QQII", 42, 43, 100, 1234500)
    assert len(m) == 35
    msg = parse(m)
    assert msg == Replace(locate=1, ts=123456789, og_ref=42, new_ref=43, shares=100, price=1234500)

    # Hint: len(m) should be 35. Use two DIFFERENT refs, or you won't notice a swap.
    ...



def test_executed_with_price():
    m = make_header(b"C") + struct.pack(">QIQcI", 42, 100, 1234567890123456789, b"Y", 1234500)
    assert len(m) == 36
    msg = parse(m)
    assert msg == ExecutedWithPrice(locate=1, ts=123456789, ref=42, shares=100, match_nbr=1234567890123456789, printable=True, price=1234500)
    # Hint: len(m) should be 36.
    ...
