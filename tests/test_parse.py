#!/usr/bin/env python3
"""Raw region parser against lw_print output written by test_crash."""
import pathlib
import struct
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lwparse


def check(condition, message):
    if not condition:
        raise AssertionError(message)


build = pathlib.Path(sys.argv[1])
regions = sorted(p for p in build.glob("region-*.bin") if p.name != "region-empty.bin")
check(regions, "test_crash did not write raw regions")

for path in regions:
    expected = path.with_name(path.name.replace("region-", "export-").replace(".bin", ".txt")).read_bytes()
    actual = lwparse.lwdecode.render(lwparse.parse_region(path.read_bytes()))
    check(actual == expected, f"{path}: parsed text differs from lw_print")

# The CLI's second input format is a debugger-friendly whitespace-separated
# hex dump. Exercise it through the same loader used by main().
sample = regions[0].read_bytes()
with tempfile.NamedTemporaryFile("w", suffix=".hex") as f:
    f.write("\n".join(sample[i:i + 32].hex(" ") for i in range(0, len(sample), 32)))
    f.flush()
    check(lwparse.load(f.name) == sample, "hex dump did not round-trip")

# Header validation is strict, and a bad CRC at the newest record must keep
# that record out of the recovered history.
bad = bytearray(regions[-1].read_bytes())
bad[0:4] = b"bad!"
try:
    lwparse.parse_region(bad)
except lwparse.ParseError:
    pass
else:
    raise AssertionError("bad magic was accepted")

raw = bytearray(regions[-1].read_bytes())
size, head = struct.unpack_from("<II", raw, 4)
raw[24 + ((head - 2) & (size - 1))] ^= 1
before = lwparse.parse_region(regions[-1].read_bytes())
after = lwparse.parse_region(raw)
check(len(after) < len(before), "record with a bad CRC was accepted")

print(f"raw parser: {len(regions)} regions match lw_print; hex and CRC checks pass")
