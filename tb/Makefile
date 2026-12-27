# Which block to test. Pick another with:  make TOP=be16_reader
TOP ?= counter

SIM ?= verilator
TOPLEVEL_LANG = verilog
VERILOG_SOURCES = $(PWD)/../rtl/$(TOP).sv
COCOTB_TOPLEVEL = $(TOP)
COCOTB_TEST_MODULES = test_$(TOP)
SIM_BUILD = sim_build/$(TOP)
EXTRA_ARGS += --trace
include $(shell cocotb-config --makefiles)/Makefile.sim
