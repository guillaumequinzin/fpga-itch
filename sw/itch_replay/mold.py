"""MoldUDP64: the envelope Nasdaq puts ITCH messages in.

One packet holds several messages:

    | session   | sequence  | count   | length | message | length | message | ...
    | 10 bytes  | 8 bytes   | 2 bytes | 2      | ...     | 2      | ...     |
    '-------- 20-byte header ---------'

    session   a name for today's feed (any 10 letters for us)
    sequence  the number of the FIRST message in this packet
    count     how many messages are in this packet

Spec (short): https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/moldudp64.pdf
"""
import struct

HEADER = struct.Struct(">10sQH")     # same codes as in parser.py: 10 + 8 + 2 = 20 bytes
SESSION = b"FPGAITCH01"              # exactly 10 bytes


def pack(seq, msgs):
    """Build one packet (bytes) from a list of messages."""
    packet = HEADER.pack(SESSION, seq, len(msgs))
    for m in msgs:
        packet += len(m).to_bytes(2, "big") + m
    return packet
    # Step 1: packet = HEADER.pack(session, seq, how many messages)
    # Step 2: for each message, add its 2-byte length, then the message itself:
    #             packet += len(m).to_bytes(2, "big") + m
    # Step 3: return packet
    


def unpack(packet):
    """The reverse: returns (seq, list of messages)."""
    _session, seq, count = HEADER.unpack(packet[:20])
    pos = 20
    msgs = []
    for _ in range(count):
        n = int.from_bytes(packet[pos:pos + 2], "big")
        msgs.append(packet[pos + 2:pos + 2 + n])
        pos += 2 + n
    return seq, msgs
    # Step 1: _session, seq, count = HEADER.unpack(packet[:20])
    # Step 2: pos = 20, msgs = []        pos is where we are in the packet
    # Step 3: repeat count times:        for _ in range(count):
    #             n = the 2-byte length at pos      int.from_bytes(packet[pos:pos + 2], "big")
    #             the message is the n bytes after it, so append it to msgs
    #             move pos forward past the length AND the message
    # Step 4: return seq, msgs
    # You'll build this same logic in hardware soon, so make sure it makes sense to you.
   


def group(messages, max_bytes=1400):
    """Yield lists of messages that fit in one packet. (done)

    An Ethernet packet holds about 1500 bytes, so we can't put everything in one.
    """
    batch, size = [], 20
    for m in messages:
        if batch and size + 2 + len(m) > max_bytes:
            yield batch
            batch, size = [], 20
        batch.append(m)
        size += 2 + len(m)
    if batch:
        yield batch
