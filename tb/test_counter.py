import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge

@cocotb.test()
async def counts_up(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # TODO: hold reset (dut.rst.value = 1) for a couple of clock edges, then release it

    for expected in range(1, 20):
        await FallingEdge(dut.clk)   # check halfway between rising edges, when the value is stable
        # TODO: assert int(dut.count.value) == expected % 16