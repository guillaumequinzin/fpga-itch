"""Order book for ONE stock: messages in, best bid and best ask out.

THE IDEA
    orders: every live order, looked up by its ref number.
            Needed because E, X, D, C and U only give you a ref, not the side or price.
    bids:   total shares waiting at each BUY price    {price: shares}
    asks:   total shares waiting at each SELL price   {price: shares}

    Best bid = the HIGHEST buy price.   Best ask = the LOWEST sell price.

EXAMPLE
    add ref=1 buy 100 @ 500      orders {1: ...}          bids {500: 100}
    add ref=2 buy  50 @ 500      orders {1: ..., 2: ...}  bids {500: 150}
    20 shares of ref=1 trade     ref 1 has 80 left        bids {500: 130}
    delete ref=2                 orders {1: ...}          bids {500: 80}

Work from top to bottom. After each method, run:  pytest -q -x test_book.py
(-x stops at the first failure, so you see one problem at a time.)
"""

import sys
from collections import defaultdict
from dataclasses import dataclass

from parser import (read_messages, parse, AddOrder, Delete, Cancel, Executed, Replace, ExecutedWithPrice)


@dataclass
class Order:             # what we remember about each live order (done)
    is_buy: bool
    price: int
    shares: int          # shares still left


class Book:
    def __init__(self):  # (done)
        self.orders = {}                 # ref -> Order
        self.bids = defaultdict(int)     # price -> total shares
        self.asks = defaultdict(int)     # defaultdict: a new price starts at 0

    def side(self, is_buy):
        """The dict for that side: bids for a buy, asks for a sell. (done)"""
        return self.bids if is_buy else self.asks

    # ---------- 1. Changing the book ----------

    def add(self, ref, is_buy, price, shares):
        self.orders[ref] = Order(is_buy, price, shares)
        self.side(is_buy)[price] += shares


    def reduce(self, ref, shares):
        """Some shares leave an order (traded or cancelled)."""
        order = self.orders[ref]
        levels = self.side(order.is_buy)
        levels[order.price] -= shares
        if levels[order.price] == 0:
            del levels[order.price]
        order.shares -= shares
        if order.shares == 0:
            del self.orders[ref]

    def delete(self, ref):
        """The whole order is gone."""
        self.reduce(ref, self.orders[ref].shares)

    def replace(self, og_ref, new_ref, price, shares):
        """The old order goes away and a new one takes its place."""
        is_buy = self.orders[og_ref].is_buy
        self.delete(og_ref)
        self.add(new_ref, is_buy, price, shares)

    # ---------- 2. Reading the book ----------

    def best_bid(self):
        """(price, total shares) of the highest buy price, or None if there are no buys."""
        if not self.bids:
            return None
        price = max(self.bids)
        return (price, self.bids[price])
    def best_ask(self):
        """(price, total shares) of the lowest sell price, or None if there are no sells."""
        if not self.asks:
            return None
        price = min(self.asks)
        return (price, self.asks[price])

    # ---------- 3. Connecting it to the parser ----------

    def apply(self, msg):
        """Take one parsed message and call the right method above."""
        if isinstance(msg, AddOrder):
            self.add(msg.ref, msg.is_buy, msg.price, msg.shares)
        elif isinstance(msg, Delete):
            self.delete(msg.ref)
        elif isinstance(msg, Replace):
            self.replace(msg.og_ref, msg.new_ref, msg.price, msg.shares)
        elif isinstance(msg, (Cancel, Executed, ExecutedWithPrice)):
            self.reduce(msg.ref, msg.shares)


# ---------- 4. Try it on real data (done) ----------
# From ~/fpga-itch:  python sw/ref_book/book.py data/sample.itch SPY

if __name__ == "__main__":
    path, stock = sys.argv[1], sys.argv[2]
    books = defaultdict(Book)            # one Book per stock, by locate number
    locate = None
    for m in read_messages(path):
        msg = parse(m)
        if msg is None:                  # a type we don't care about
            continue
        books[msg.locate].apply(msg)
        if isinstance(msg, AddOrder) and msg.stock == stock:
            locate = msg.locate
    if locate is None:
        sys.exit(f"No orders for {stock} in this file")
    book = books[locate]
    print(stock, "live orders:", len(book.orders))
    for name, best in (("best bid", book.best_bid()), ("best ask", book.best_ask())):
        print(f"  {name}: ${best[0] / 10000:.4f} x {best[1]} shares" if best else f"  {name}: none")
