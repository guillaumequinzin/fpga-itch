"""BBO trace: write one CSV line each time a stock's best bid or ask changes.

This is the ANSWER KEY. Later, the FPGA and the C++ version must produce the same lines.
(BBO = Best Bid and Offer. "Offer" is another word for ask.)

Run from ~/fpga-itch:
    python sw/ref_book/trace.py data/sample.itch data/expected_bbo.csv SPY QQQ
"""
import csv
import sys

from book import Book
from parser import read_messages, parse, AddOrder

COLUMNS = ["msg_num", "stock", "bid_price", "bid_shares", "ask_price", "ask_shares"]


def bbo(book):
    """The 4 numbers we compare: (bid_price, bid_shares, ask_price, ask_shares).

    An empty side counts as 0, 0, because hardware has no "None".
        book with a buy of 100 @ 500 and no sells  ->  (500, 100, 0, 0)
    """
    # Hint: best_bid() gives (price, shares) or None.
    #       "x or (0, 0)" means: use x, but if x is None use (0, 0) instead.
    #       Two tuples can be joined with +:  (1, 2) + (3, 4) is (1, 2, 3, 4)
    raise NotImplementedError("TODO: bbo")


def trace(messages, stocks):
    """Yield one row (msg_num, stock, 4 bbo numbers) each time the BBO changes."""
    books = {}           # locate -> Book, only for the stocks we want
    names = {}           # locate -> stock name
    last = {}            # locate -> the BBO we wrote last time

    for msg_num, m in enumerate(messages, start=1):    # enumerate counts for us: 1, 2, 3...
        msg = parse(m)
        if msg is None:
            continue
        if isinstance(msg, AddOrder) and msg.stock in stocks and msg.locate not in books:
            books[msg.locate] = Book()                 # first time we see this stock
            names[msg.locate] = msg.stock
            last[msg.locate] = (0, 0, 0, 0)
        if msg.locate not in books:                    # a stock we don't follow
            continue

        # Step 1: apply msg to the right book:  books[msg.locate]
        # Step 2: now = bbo(that same book)
        # Step 3: if now is different from last[msg.locate]:
        #             yield (msg_num, names[msg.locate]) + now
        #             and remember it:  last[msg.locate] = now
        raise NotImplementedError("TODO: trace")


if __name__ == "__main__":               # (done)
    path, out, stocks = sys.argv[1], sys.argv[2], set(sys.argv[3:])
    n = 0
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for row in trace(read_messages(path), stocks):
            w.writerow(row)
            n += 1
    print(f"{n} BBO changes written to {out}")
