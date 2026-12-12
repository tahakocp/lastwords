#!/usr/bin/env python3
"""Verify that the QEMU fault came from a FreeRTOS task's process stack."""
import re
import subprocess
import sys

text = open(sys.argv[1], encoding="utf-8").read()
elf = sys.argv[2]
symbols = subprocess.check_output(
    ["arm-none-eabi-nm", "-n", elf], text=True
)

def address(name):
    match = re.search(rf"^([0-9a-f]+) [a-zA-Z] {name}$", symbols, re.M)
    if not match:
        raise SystemExit(f"missing symbol: {name}")
    return int(match.group(1), 16)

heap_start = address("ucHeap")
heap_end = heap_start + 4096
sp_match = re.search(r"\bsp=(0x[0-9a-f]+)", text)
sp = int(sp_match.group(1), 16) if sp_match else 0

expected = [
    r"^boot 0: starting FreeRTOS task$",
    r"^boot 1: recovered task fault$",
    r"faulting from FreeRTOS task on PSP",
    r"HardFault PRECISERR FORCED",
    r"bfar=0x30000000",
    r"pc -> fault_in_task  main\.c:\d+",
]
missing = [pattern for pattern in expected if not re.search(pattern, text, re.M)]
if not heap_start <= sp < heap_end:
    missing.append(f"fault SP {sp:#010x} inside FreeRTOS heap [{heap_start:#010x}, {heap_end:#010x})")

if missing:
    print("FreeRTOS PSP fault: FAIL")
    for item in missing:
        print(f"  missing: {item}")
    raise SystemExit(1)

print(f"FreeRTOS PSP fault: ok (task SP {sp:#010x} is inside the FreeRTOS heap)")
