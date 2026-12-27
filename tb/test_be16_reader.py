"""Run from tb/ with:  make TOP=be16_reader        (all written for you)

Every test changes the inputs on the falling edge. The circuit sees them at the next
rising edge, and we look at the outputs on the falling edge after that.
"""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge


async def start(dut):
    """Start the clock and reset the circuit."""
    cocotb.start_soon(Clock(dut.clk, 8, unit="ns").start())      # 125 MHz, like gigabit Ethernet
    dut.rst.value = 1
    dut.valid.value = 0
    dut.data.value = 0
    for _ in range(3):
        await FallingEdge(dut.clk)
    dut.rst.value = 0


async def tick(dut, byte=None):
    """One clock tick. Sends a byte, or nothing if byte is None. Returns done."""
    dut.valid.value = 0 if byte is None else 1
    dut.data.value = 0xEE if byte is None else byte              # 0xEE = junk to be ignored
    await FallingEdge(dut.clk)
    return int(dut.done.value)


async def send_and_check(dut, n, gap=0):
    """Send n as 2 bytes, with gap empty ticks in between."""
    high, low = n.to_bytes(2, "big")
    assert await tick(dut, high) == 0, "done must stay 0 after only one byte"
    for _ in range(gap):
        assert await tick(dut) == 0, "done must stay 0 while waiting for the second byte"
    assert await tick(dut, low) == 1, "done must be 1 after the second byte"
    got = int(dut.value.value)
    assert got == n, f"expected {n:#06x}, got {got:#06x}"


@cocotb.test()
async def one_number(dut):
    await start(dut)
    await send_and_check(dut, 300)


@cocotb.test()
async def done_lasts_one_tick(dut):
    await start(dut)
    await send_and_check(dut, 300)
    assert await tick(dut) == 0, "done must go back to 0 after one tick"


@cocotb.test()
async def numbers_back_to_back(dut):
    await start(dut)
    for _ in range(100):
        await send_and_check(dut, random.randrange(65536))


@cocotb.test()
async def with_random_gaps(dut):
    await start(dut)
    for _ in range(100):
        await send_and_check(dut, random.randrange(65536), gap=random.randrange(4))
        for _ in range(random.randrange(3)):
            assert await tick(dut) == 0
