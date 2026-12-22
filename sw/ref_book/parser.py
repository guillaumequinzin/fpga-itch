"""ITCH 5.0 parser: bytes in, message objects out."""
import gzip
import struct
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import islice


# ---------- 1. Reading the file ----------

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

@dataclass
class AddOrder:          # covers both 'A' and 'F'
    locate: int
    ts: int
    ref: int
    is_buy: bool
    shares: int
    stock: str
    price: int

# TODO: dataclasses for Executed (E), ExecutedWithPrice (C), Cancel (X), Delete (D), Replace (U).
#       Keep only the fields the book needs: ref, shares, price, new_ref...


# ---------- 3. Parsing ----------

def parse_header(m: bytes):
    """Common first 11 bytes: returns (locate, ts)."""
    locate, _tracking = struct.unpack(">HH", m[1:5])
    ts = int.from_bytes(m[5:11], "big")     # 6 bytes: no struct code for that
    return locate, ts

def parse_add(m: bytes) -> AddOrder:
    locate, ts = parse_header(m)
    ref, side, shares, stock, price = struct.unpack(">QcI8sI", m[11:36])
    return AddOrder(locate, ts, ref, side == b"B", shares, stock.decode().strip(), price)

# TODO: parse_executed(m), parse_exec_price(m), parse_cancel(m), parse_delete(m), parse_replace(m)
#       Pattern: parse_header, then struct.unpack on the bytes after offset 11.
#       Hint for X: ">QI" on m[11:23]

PARSERS = {
    b"A": parse_add,
    b"F": parse_add,     # F = A + 4 extra bytes at the end, which parse_add just ignores
    # TODO: b"E": ..., b"C": ..., b"X": ..., b"D": ..., b"U": ...
}

def parse(m: bytes):
    """Return a message object, or None for types we don't care about."""
    fn = PARSERS.get(m[0:1])
    return fn(m) if fn else None


# ---------- 4. Try it on the real file ----------

if __name__ == "__main__":
    path = sys.argv[1]
    counts = Counter(m[0:1] for m in islice(read_messages(path), 1_000_000))
    for t, n in counts.most_common():
        print(t.decode(), n)
    # TODO: also print the first 5 parsed AddOrders to eyeball them