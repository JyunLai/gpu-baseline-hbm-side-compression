#!/usr/bin/env python3
import argparse
import csv
from pathlib import Path
from collections import Counter

def addr_to_hbm2_vec(addr, dram_id, num_channels):
    """
    Convert a GPU physical address into Ramulator HBM2 addr_vec:
      [Channel, PseudoChannel, BankGroup, Bank, Row, Column]

    Assumption:
      - Accel-Sim dram_id is preserved as HBM channel.
      - One HBM2 column = 32B.
      - One row = 128 columns = 4096B.
      - PseudoChannel = 2
      - BankGroup = 4
      - Bank = 4

    This is a replay mapping for preserving request stream structure,
    not a bit-exact reproduction of Accel-Sim's internal DRAM mapping.
    """
    channel = dram_id % num_channels

    word32 = addr // 32
    col = word32 % 128

    x = word32 // 128
    pc = x % 2
    x //= 2

    bg = x % 4
    x //= 4

    bank = x % 4
    x //= 4

    row = x

    return channel, pc, bg, bank, row, col

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--channels", type=int, default=16)
    ap.add_argument("--mode", choices=["reads", "all"], default="reads")
    args = ap.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    n_in = 0
    n_out = 0
    rw = Counter()
    sizes = Counter()
    channels = Counter()

    with open(inp, newline="") as f, open(out, "w") as g:
        reader = csv.DictReader(f)

        for r in reader:
            n_in += 1

            is_write = int(r["is_write"])
            if args.mode == "reads" and is_write:
                continue

            addr = int(r["addr"])
            dram_id = int(r["dram_id"])

            ch, pc, bg, bank, row, col = addr_to_hbm2_vec(
                addr=addr,
                dram_id=dram_id,
                num_channels=args.channels,
            )

            op = "W" if is_write else "R"
            g.write(f"{op} {ch},{pc},{bg},{bank},{row},{col}\n")

            n_out += 1
            rw[op] += 1
            sizes[r["data_size"]] += 1
            channels[ch] += 1

    print(f"input={inp}")
    print(f"output={out}")
    print(f"mode={args.mode}")
    print(f"channels={args.channels}")
    print(f"num_input_requests={n_in}")
    print(f"num_output_requests={n_out}")
    print(f"op_distribution={dict(rw)}")
    print(f"data_size_distribution={dict(sizes)}")
    print(f"channel_distribution={dict(sorted(channels.items()))}")

if __name__ == "__main__":
    main()
