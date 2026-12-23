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

from parser import (read_messages, parse, AddOrder, Delete, Cancel, Executed,
                    Replace, ExecutedWithPrice)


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
        """A new order arrives."""
        # Step 1: save an Order in self.orders under its ref.
        # Step 2: add its shares to that price:  self.side(is_buy)[price] += ...
        raise NotImplementedError("TODO: add")

    def reduce(self, ref, shares):
        """Some shares leave an order (traded or cancelled)."""
        # Step 1: look up the order by its ref.
        # Step 2: subtract shares from the order AND from its price level.
        # Step 3: if the price level is now 0, remove it:  del levels[price]
        #         (or an empty price could still look like the best one!)
        # Step 4: if the order has 0 shares left, remove it from self.orders.
        # Hint: levels = self.side(order.is_buy) saves typing.
        raise NotImplementedError("TODO: reduce")

    def delete(self, ref):
        """The whole order is gone."""
        # Hint: one line. Deleting is the same as reducing by ALL its remaining shares.
        raise NotImplementedError("TODO: delete")

    def replace(self, og_ref, new_ref, price, shares):
        """The old order goes away and a new one takes its place."""
        # Hint: the message has no side, so read is_buy from the old order
        #       BEFORE you delete it. Then use delete() and add().
        raise NotImplementedError("TODO: replace")

    # ---------- 2. Reading the book ----------

    def best_bid(self):
        """(price, total shares) of the highest buy price, or None if there are no buys."""
        # Hint: "if not self.bids: return None", then max(self.bids) is the highest price.
        raise NotImplementedError("TODO: best_bid")

    def best_ask(self):
        """(price, total shares) of the lowest sell price, or None if there are no sells."""
        raise NotImplementedError("TODO: best_ask")

    # ---------- 3. Connecting it to the parser ----------

    def apply(self, msg):
        """Take one parsed message and call the right method above."""
        if isinstance(msg, AddOrder):
            self.add(msg.ref, msg.is_buy, msg.price, msg.shares)
        # TODO: elif for Delete, then Replace.
        # TODO: elif for Cancel, Executed and ExecutedWithPrice. All three just remove
        #       shares, so one line covers them:  isinstance(msg, (Cancel, Executed, ...))
        # Careful: ExecutedWithPrice has a price, but ignore it here. It's the price of
        #       the trade. The order was waiting in the book at its ORIGINAL price.
        else:
            raise NotImplementedError(f"TODO: apply {type(msg).__name__}")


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
