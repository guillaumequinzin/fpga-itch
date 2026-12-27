"""Turn an ITCH file into a .pcap: a recording of network packets. (all done)

Run from ~/fpga-itch:
    python sw/itch_replay/make_pcap.py data/sample.itch data/replay.pcap 5000
The last number is how many messages to use. Leave it out to use the whole file.

The FPGA simulation will read these packets, as if they came through the cable.
"""
import sys
from itertools import islice
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ref_book"))  # to find parser.py

from scapy.all import Ether, IP, UDP, PcapWriter

from mold import pack, group
from parser import read_messages

# Made-up addresses for our private laptop-to-board network.
SRC_MAC, DST_MAC = "02:00:00:00:00:01", "02:00:00:00:00:02"
SRC_IP, DST_IP = "192.168.1.10", "192.168.1.20"
PORT = 26400                          # the FPGA will only accept packets sent to this port

if __name__ == "__main__":
    path, out = sys.argv[1], sys.argv[2]
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
    seq, packets = 1, 0               # the first message of the file is number 1
    with PcapWriter(out, sync=False) as w:
        for msgs in group(islice(read_messages(path), limit)):
            w.write(Ether(src=SRC_MAC, dst=DST_MAC) / IP(src=SRC_IP, dst=DST_IP)
                    / UDP(sport=PORT, dport=PORT) / pack(seq, msgs))
            seq += len(msgs)
            packets += 1
    print(f"{seq - 1} messages in {packets} packets written to {out}")
