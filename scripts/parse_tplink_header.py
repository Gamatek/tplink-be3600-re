#!/usr/bin/env python3
import os
import sys
import struct
import math
from collections import Counter


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <firmware.bin>")
        sys.exit(1)

    path = sys.argv[1]
    actual_size = os.path.getsize(path)

    with open(path, "rb") as f:
        header = f.read(0x140)
        f.seek(0x130)
        sample = f.read(1024 * 1024)  # 1 MB sample for quick entropy check

    declared_size = struct.unpack(">I", header[0x00:0x04])[0]
    checksum = header[0x04:0x14].hex()
    fw_type_raw = header[0x14:0x110].split(b"\x00", 1)[0]
    fw_type = fw_type_raw.decode("ascii", errors="replace").strip()

    block_meta = header[0x110:0x130]
    entropy = shannon_entropy(sample)

    print(f"File          : {os.path.basename(path)}")
    print(f"Actual size   : {actual_size} bytes ({actual_size / (1024*1024):.2f} MB)")
    print(f"Header size   : {declared_size} bytes (diff: {actual_size - declared_size} bytes)")
    print(f"Header hash   : {checksum}")
    print(f"Firmware tag  : {fw_type}")
    print(f"Meta block    : {block_meta.hex(' ')}")
    print(f"Payload sample entropy (0-8 bits/byte): {entropy:.4f}")


if __name__ == "__main__":
    main()