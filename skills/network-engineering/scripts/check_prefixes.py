"""Find overlapping IPv4 and IPv6 prefixes in one routing domain, offline."""

import argparse
from ipaddress import ip_network
from itertools import combinations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", nargs="+", help="Canonical network/prefix-length")
    args = parser.parse_args()
    if not 2 <= len(args.prefixes) <= 256:
        parser.error("Supply 2 to 256 prefixes in the same routing domain.")
    networks = []
    for value in args.prefixes:
        if "/" not in value:
            parser.error(f"Missing prefix length for {value}")
        try:
            networks.append(ip_network(value, strict=True))
        except ValueError as error:
            parser.error(str(error))

    count = 0
    for left, right in combinations(networks, 2):
        if left.version != right.version or not left.overlaps(right):
            continue
        count += 1
        if left == right:
            print(f"Duplicate: {left}")
        elif left.subnet_of(right):
            print(f"{left} is inside {right}")
        else:
            print(f"{right} is inside {left}")
    print(f"Overlapping pairs: {count}")


if __name__ == "__main__":
    main()
