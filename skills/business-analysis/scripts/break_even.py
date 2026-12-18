"""Calculate whole-unit break-even and the result at capacity for one period."""

import argparse
from decimal import Decimal, InvalidOperation


def amount(text):
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError("Use a decimal amount.") from error
    if not value.is_finite() or value < 0 or value >= 10**12 or value.as_tuple().exponent < -6:
        raise argparse.ArgumentTypeError("Use 0 to below 10^12 with up to six decimal places.")
    return value if value else Decimal(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--price", type=amount, required=True, help="Revenue per unit")
    parser.add_argument("--variable", type=amount, required=True, help="Variable cost per unit")
    parser.add_argument("--fixed", type=amount, required=True, help="Fixed cost per period")
    parser.add_argument("--capacity", type=int, required=True, help="Maximum units per period")
    args = parser.parse_args()
    if not 0 <= args.capacity < 10**10:
        parser.error("Capacity must be a whole number from 0 to 9999999999.")
    contribution = args.price - args.variable
    print(f"Contribution per unit: {contribution:f}")
    print(f"Result at capacity: {args.capacity * contribution - args.fixed:f}")
    if contribution <= 0:
        if args.fixed == 0:
            print("Break-even at zero volume. No profitable volume.")
        else:
            print("No break-even at nonnegative volume.")
        return
    whole, remainder = divmod(args.fixed, contribution)
    required = int(whole) + int(remainder != 0)
    print(f"Minimum units to cover costs: {required}")
    print(f"Units above capacity needed: {max(0, required - args.capacity)}")


if __name__ == "__main__":
    main()
