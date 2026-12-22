import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, FallingEdge

@cocotb.test()
async def counts_up(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)  # wait for a few clock cycles
    dut.rst.value = 0
    await FallingEdge(dut.clk)   # wait for the next falling edge of the clock
    prev = int(dut.count.value)

    # TODO: hold reset (dut.rst.value = 1) for a couple of clock edges, then release it

    for expected in range(1, 20):
        await FallingEdge(dut.clk)   # check halfway between rising edges, when the value is stable
        now = int(dut.count.value)
        assert now == (prev + 1) % 16, f"expected {(prev + 1) % 16}, got {now}"
        prev = now
        # TODO: assert int(dut.count.value) == expected % 16