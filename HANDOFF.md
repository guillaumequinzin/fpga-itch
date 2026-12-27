# Handoff: fpga-itch (Dec 27, 2026)

Read this first in a new Claude Code conversation. It says what exists, what was checked, and what comes next.

## The project

Build a Nasdaq ITCH 5.0 feed handler and order book on an FPGA, measure its latency in clock cycles, and compare it with a C++ version.

- **Board:** Alinx AX7035B (Artix-7 XC7A35T, gigabit Ethernet). Ordered; ask whether it has arrived.
- **Repo:** `~/fpga-itch` in WSL2 Ubuntu, branch `itch-parser`. `main` doesn't have this work yet.

## How the user wants help

- Simple words: the plain idea and a small example first, then step by step.
- **Skeletons with TODOs and hints, not finished solutions**, unless they ask. This matters most for the FPGA code, which they want to write themselves.
- New to Linux: say what each command does and where to run it.
- They didn't want to write the C++ version, so Claude wrote that one.

## What's done

| Piece | File | Written by |
|---|---|---|
| 4-bit counter (first hardware test) | `rtl/counter.sv`, `tb/test_counter.py` | user |
| ITCH parser | `sw/ref_book/parser.py` | user, from a skeleton |
| Order book | `sw/ref_book/book.py` | user, from a skeleton |
| BBO trace (the answer key) | `sw/ref_book/trace.py` | user, from a skeleton |
| MoldUDP64 pack/unpack | `sw/itch_replay/mold.py` | user, from a skeleton |
| ITCH file to `.pcap` | `sw/itch_replay/make_pcap.py` | Claude |
| C++ order book with timing | `sw/book_cpp/book.cpp` | Claude |

Checked on Dec 27:

- Python tests: 19 pass in `sw/ref_book`, 3 pass in `sw/itch_replay`.
- `data/sample.itch` for SPY: 138 live orders, bid $673.4600 x 180, ask $673.5100 x 120.
- The C++ CSV is byte-for-byte the same as the Python answer key for SPY and QQQ (620 changes). A one-off run on AAPL, TSLA, NVDA, MARA and TQQQ matched too (1501 changes).

## Data files (`data/`, not in git)

| File | What it is |
|---|---|
| `S121825-v50.txt.gz` | link to the full-day file in Windows Downloads (11.9 GB) |
| `sample.itch` | 100,000 messages, starting at the day's first order |
| `sample.txt` | a readable extract |
| `expected_bbo.csv` | **the answer key**: SPY and QQQ, 620 best bid/ask changes |
| `cpp_bbo.csv` | the C++ output, identical to the answer key |
| `replay.pcap` | the first 5,000 messages of `sample.itch` in 127 packets, UDP port 26400 |

`msg_num` in the CSV counts from 1 at the start of `sample.itch`, and matches the MoldUDP64 sequence numbers in the `.pcap`. The `.pcap` covers only messages 1 to 5000, so compare it only with CSV lines up to `msg_num` 5000.

## The C++ result, and its limit

About **30 ns per message** (median), and 130 to 170 ns at the 99th percentile, on the user's laptop (Ryzen 7 8845HS, inside WSL).

This covers decoding, updating the book and reading the best prices, with the message **already in memory**. It leaves out the network card and Linux, so it isn't a fair number to put against the FPGA. The fair comparison is packet arrives to answer ready, for both. That measurement doesn't exist yet and needs the board.

It's a plain standard-library design (`std::unordered_map` and `std::map`). Call it a typical C++ version, not an industry-standard or tuned one.

## Uncommitted FPGA files

Claude made these before the user asked for no more FPGA code in that conversation. They were left out of the commit on purpose:

- `rtl/be16_reader.sv`: a skeleton with 3 TODOs. The logic isn't written.
- `tb/test_be16_reader.py`: 4 tests. They fail on the skeleton and passed with a trial solution, which wasn't kept.
- `tb/Makefile`: now takes `TOP=`, so one Makefile tests any block. Plain `make` still tests the counter.

The user hasn't said whether to keep them.

## What's next

1. **2-byte reader** (`be16_reader`): bytes arrive one per clock, so remember the first and join it to the second.
2. The other FPGA blocks, in simulation: UDP parser, MoldUDP64 parser, ITCH decoder, hardware order book.
3. **Full test:** play `replay.pcap` into the design and compare with `expected_bbo.csv`.
4. When the board arrives: install Vivado (ML Standard 2025.2, Artix-7 only) and Wireshark on Windows, blink an LED, then UART, Ethernet receive and a cycle counter. Live packet sending is also still to write.
5. Measure both sides fairly and write the README, which only has a title now.

## Commands

Run these in the WSL terminal. Do this first in every new terminal:

```bash
cd ~/fpga-itch
source .venv/bin/activate
```

Python tests:

```bash
(cd sw/ref_book && pytest -q)
(cd sw/itch_replay && pytest -q)
```

Rebuild the answer key, then build the C++ version and compare. `cmp` prints nothing when the files are identical:

```bash
python sw/ref_book/trace.py data/sample.itch data/expected_bbo.csv SPY QQQ
make -C sw/book_cpp
sw/book_cpp/book data/sample.itch data/cpp_bbo.csv SPY QQQ
cmp data/cpp_bbo.csv data/expected_bbo.csv
```

Hardware tests:

```bash
cd tb
make                    # the counter
make TOP=be16_reader    # the 2-byte reader
```

## Good to know

- cocotb is 2.x: use `COCOTB_TOPLEVEL` and `COCOTB_TEST_MODULES`, not the old names in most tutorials.
- Verilator comes from OSS CAD Suite in `~/tools`, added to PATH by `~/.bashrc`.
- ITCH numbers are big-endian. Prices are integers: divide by 10,000 for dollars.
- An empty side of the book is written as `0,0`, because hardware has no `None`.

## Guides (private claude.ai pages)

- Parser explained line by line: https://claude.ai/artifact/GBVDicHQLB6BNWuyfrt37p
- Coding guide: https://claude.ai/artifact/61nfmUZX9sjkXRrsh2NxRW
- Roadmap (its dates are out of date): https://claude.ai/artifact/CY9BB5pAM726aVuRDE3fGy
- Verilog and cocotb primer: https://claude.ai/artifact/PWpKNPBrowvCTzMdnBQMsH
