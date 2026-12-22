"""ITCH 5.0 parser: bytes in, message objects out.

Spec: https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/NQTVITCHspecification.pdf
    Data types (integers, prices, text) ... p.4
    A  Add Order ...................... 1.3.1, p.13   (done)
    F  Add Order with MPID ............ 1.3.2, p.13   (done)
    E  Order Executed ................. 1.4.1, p.14
    C  Order Executed With Price ...... 1.4.2, p.14-15
    X  Order Cancel ................... 1.4.3, p.15
    D  Order Delete ................... 1.4.4, p.15
    U  Order Replace .................. 1.4.5, p.15-16

HOW TO TURN A SPEC TABLE INTO A struct FORMAT
    The spec gives each field an Offset (where it starts) and a Length (bytes).
    Skip the first 11 bytes (parse_header does those), then write one code per field:
        Integer, length 8 -> Q       Alpha, length 1 -> c
        Integer, length 4 -> I       Alpha, length 8 -> 8s
        Price(4), length 4 -> I      (keep it an int: 1234500 means $123.45)
    Put ">" in front (big-endian). Slice from 11 to (last offset + its length).

    Worked example, Add Order: ref(8) side(1) shares(4) stock(8) price(4)
        format ">QcI8sI", last field is offset 32 length 4, so the slice is m[11:36]
"""
import gzip
import struct
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import islice


# ---------- 1. Reading the file (done) ----------

def read_messages(path):
    """Yield one raw message (bytes) at a time. Each is preceded by a 2-byte length."""
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        while True:
            hdr = f.read(2)
            if len(hdr) < 2:
                return
            n = int.from_bytes(hdr, "big")
            yield f.read(n)


# ---------- 2. Message types ----------
# Every message has locate and ts. Add the other fields under each TODO.

@dataclass
class AddOrder:          # 'A' and 'F' (done, use it as your model)
    locate: int
    ts: int
    ref: int
    is_buy: bool
    shares: int
    stock: str
    price: int


@dataclass
class Delete:            # 'D': the whole order is gone
    locate: int
    ts: int
    ref: int
   


@dataclass
class Cancel:            # 'X': part of an order is removed
    locate: int
    ts: int
    ref: int
    shares: int
   


@dataclass
class Executed:          # 'E': part or all of an order traded
    locate: int
    ts: int
    ref: int
    shares: int
    match_nbr: int
    


@dataclass
class Replace:           # 'U': old order removed, new one takes its place
    locate: int
    ts: int
    og_ref: int
    new_ref: int
    shares: int
    price: int
   


@dataclass
class ExecutedWithPrice:  # 'C': like E, but traded at a different price
    locate: int
    ts: int
    ref: int
    shares: int
    match_nbr: int
    printable: bool
    price: int
    


# ---------- 3. Parsing ----------

def parse_header(m: bytes):
    """Common first 11 bytes: returns (locate, ts). (done)"""
    locate, _tracking = struct.unpack(">HH", m[1:5])
    ts = int.from_bytes(m[5:11], "big")     # 6 bytes: no struct code for that
    return locate, ts


def parse_add(m: bytes) -> AddOrder:        # (done, use it as your model)
    locate, ts = parse_header(m)
    ref, side, shares, stock, price = struct.unpack(">QcI8sI", m[11:36])
    return AddOrder(locate, ts, ref, side == b"B", shares, stock.decode().strip(), price)


# Each function below is the same 3 steps as parse_add:
#   1. locate, ts = parse_header(m)
#   2. field1, field2, ... = struct.unpack(FORMAT, m[11:END])
#   3. return TheClass(locate, ts, field1, field2, ...)
# Do them in this order, easiest first.

def parse_delete(m: bytes) -> Delete:
    locate, ts = parse_header(m)
    ref, = struct.unpack(">Q", m[11:19])  
    return Delete(locate, ts, ref)
    


def parse_cancel(m: bytes) -> Cancel:
    locate, ts = parse_header(m)
    ref, shares = struct.unpack(">QI", m[11:23])
    return Cancel(locate, ts, ref, shares)
    


def parse_executed(m: bytes) -> Executed:
    locate, ts = parse_header(m)
    ref, shares, match_nbr = struct.unpack(">QIQ", m[11:31])
    return Executed(locate, ts, ref, shares, match_nbr)
   


def parse_replace(m: bytes) -> Replace:
    locate, ts = parse_header(m)
    og_ref, new_ref, shares, price = struct.unpack(">QQII", m[11:35])
    return Replace(locate, ts, og_ref, new_ref, shares, price)
  

def parse_executed_with_price(m: bytes) -> ExecutedWithPrice:
    locate, ts = parse_header(m)
    ref, shares, match_nbr, printable, price = struct.unpack(">QIQcI", m[11:36])
    return ExecutedWithPrice(locate, ts, ref, shares, match_nbr, printable == b"Y", price)
   


# Which function handles which type letter.
# Uncomment a line once its function works.
PARSERS = {
    b"A": parse_add,
    b"F": parse_add,     # F = A + 4 extra bytes at the end, which parse_add just ignores
    b"D": parse_delete,
    b"X": parse_cancel,
    b"E": parse_executed,
    b"U": parse_replace,
    b"C": parse_executed_with_price,
}


def parse(m: bytes):
    """Return a message object, or None for types we don't care about. (done)"""
    fn = PARSERS.get(m[0:1])
    return fn(m) if fn else None


# ---------- 4. Try it on the real file ----------

if __name__ == "__main__":
    path = sys.argv[1]
    counts = Counter(m[0:1] for m in islice(read_messages(path), 1_000_000))
    for t, n in counts.most_common():
        print(t.decode(), n)

        shown = 0                          # how many we've printed so far
    for m in read_messages(path):      # m = one raw message (bytes)
        if m[0:1] == b"A":             # first byte is the type: is it an Add?
            print(parse(m))            # turn the bytes into an AddOrder and print it
            shown += 1                 # count it
        if shown == 5:                 # printed 5 already?
            break                      # leave the loop