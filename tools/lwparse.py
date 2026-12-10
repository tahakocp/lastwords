#!/usr/bin/env python3
"""Parse a raw lastwords RAM region and print it like lw_print().

    lwparse.py region.bin
    lwparse.py region.hex

Binary input is the complete byte range returned by lw_region(). Hex input
may contain whitespace between bytes.
"""
import argparse
import re
import struct
import sys

import lwdecode


MAGIC = 0x3157574C  # "LWW1" as a little-endian uint32_t
HEADER_LEN = 24
RECORD_HEADER_LEN = 8
RECORD_OVERHEAD = 11


class ParseError(Exception):
    pass


def load(path):
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) >= 4 and struct.unpack_from("<I", raw)[0] == MAGIC:
        return raw
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as e:
        raise ParseError(f"{path}: not a lastwords region or an ASCII hex dump") from e
    if not re.fullmatch(r"(?:\s*[0-9a-fA-F]{2})+\s*", text):
        raise ParseError(f"{path}: hex input must contain pairs of hexadecimal digits")
    return bytes.fromhex(text)


def parse_region(raw):
    if len(raw) < HEADER_LEN:
        raise ParseError("truncated region header")
    magic, size, head, head_inv, _boot, _boot_inv = struct.unpack_from("<6I", raw)
    if magic != MAGIC:
        raise ParseError("bad region magic")
    if size < 256 or size > 65536 or size & (size - 1):
        raise ParseError(f"invalid ring size {size}")
    if len(raw) != HEADER_LEN + size:
        raise ParseError(f"region has {len(raw)} bytes, expected {HEADER_LEN + size}")

    ring = raw[HEADER_LEN:]
    mask = size - 1
    max_payload = min(size - RECORD_OVERHEAD, 255)

    def take(pos, count):
        return bytes(ring[(pos + i) & mask] for i in range(count))

    def record_ending_at(pos):
        length = ring[(pos - 1) & mask]
        total = length + RECORD_OVERHEAD
        start = pos - total
        header_payload = take(start, RECORD_HEADER_LEN + length)
        if length > max_payload or header_payload[1] != length:
            return None
        stored_crc = struct.unpack("<H", take(start + RECORD_HEADER_LEN + length, 2))[0]
        if lwdecode.crc16(header_payload) != stored_crc:
            return None
        seq = struct.unpack_from("<H", header_payload, 2)[0]
        return start, total, seq

    def walk_back(end):
        pos = end
        used = 0
        records = []
        while used + RECORD_OVERHEAD <= size:
            record = record_ending_at(pos)
            if record is None:
                break
            start, total, seq = record
            if used + total > size:
                break
            if records and seq != (records[-1][2] - 1) & 0xFFFF:
                break
            records.append((start, total, seq))
            pos = start
            used += total
        records.reverse()
        return records

    if head_inv != (~head & 0xFFFFFFFF) and not walk_back(head):
        head = ~head_inv & 0xFFFFFFFF

    entries = []
    for start, total, seq in walk_back(head):
        record = take(start, total)
        tl, length = record[0], record[1]
        entries.append({
            "type": tl >> 4,
            "level": tl & 0xF,
            "seq": seq,
            "time": struct.unpack_from("<I", record, 4)[0],
            "data": record[RECORD_HEADER_LEN:RECORD_HEADER_LEN + length],
        })
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+", help="raw lw_region() binary or whitespace-separated hex")
    args = ap.parse_args()
    try:
        for path in args.files:
            sys.stdout.buffer.write(lwdecode.render(parse_region(load(path))))
    except (OSError, ParseError) as e:
        sys.exit(f"lwparse: {e}")


if __name__ == "__main__":
    main()
