"""Run from sw/ref_book with:  pytest -q -x test_book.py

These tests are written for you. They describe what the book should do, and they
fail until your code in book.py is right. The last two are yours to write.
"""
import pytest

from book import Book
from parser import AddOrder, Delete, Cancel, Executed, Replace, ExecutedWithPrice


def test_add():
    b = Book()
    b.add(1, True, 500, 100)
    b.add(2, True, 500, 50)          # same price: shares add up
    b.add(3, False, 510, 70)
    assert b.bids == {500: 150}
    assert b.asks == {510: 70}
    assert len(b.orders) == 3


def test_reduce_part_of_an_order():
    b = Book()
    b.add(1, True, 500, 100)
    b.reduce(1, 30)
    assert b.orders[1].shares == 70
    assert b.bids == {500: 70}


def test_reduce_to_zero_removes_everything():
    b = Book()
    b.add(1, True, 500, 100)
    b.reduce(1, 100)
    assert b.orders == {}
    assert b.bids == {}              # {500: 0} would be wrong


def test_delete_keeps_other_orders():
    b = Book()
    b.add(1, True, 500, 100)
    b.add(2, True, 500, 50)
    b.delete(1)
    assert list(b.orders) == [2]
    assert b.bids == {500: 50}


def test_replace_keeps_the_side():
    b = Book()
    b.add(1, False, 510, 100)        # a sell
    b.replace(1, 2, 505, 40)
    assert list(b.orders) == [2]
    assert b.asks == {505: 40}       # still a sell
    assert b.bids == {}


def test_best_prices():
    b = Book()
    assert b.best_bid() is None
    assert b.best_ask() is None
    b.add(1, True, 500, 100)
    b.add(2, True, 499, 10)
    b.add(3, False, 510, 70)
    b.add(4, False, 512, 5)
    assert b.best_bid() == (500, 100)
    assert b.best_ask() == (510, 70)
    b.delete(1)
    assert b.best_bid() == (499, 10)  # the next best price takes over


def test_real_order_life():
    """The real MARA order from section 2 of data/sample.txt."""
    b = Book()
    ref = 78739
    b.apply(AddOrder(6711, 0, ref, True, 840, "MARA", 100400))
    b.apply(Executed(6711, 0, ref, 62, 24643))
    assert b.best_bid() == (100400, 778)
    b.apply(Cancel(6711, 0, ref, 440))
    b.apply(Executed(6711, 0, ref, 200, 24660))
    b.apply(Executed(6711, 0, ref, 46, 24661))
    assert b.best_bid() == (100400, 92)
    b.apply(Delete(6711, 0, ref))
    assert b.best_bid() is None



def test_apply_replace():
    b = Book()
    b.add(1, True, 500, 100)
    b.apply(Replace(6711, 0, 1, 2, 50, 498))
    assert b.best_bid() == (498, 50)
    # Yours: apply an AddOrder, then a Replace with a new price.
    # Check that the best price moved.
    ...



def test_apply_executed_with_price():
    b = Book()
    b.add(1, True, 500, 100)
    b.apply(ExecutedWithPrice(6711, 0, 1, 50, 999, True, 498))
    assert b.best_bid() == (500, 50)
    # Yours: add a buy at 500, then apply an ExecutedWithPrice at a DIFFERENT price, like 498.
    # The shares must come off the 500 level.
    ...
