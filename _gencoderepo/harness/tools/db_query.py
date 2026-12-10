import sys

ORDERS = [{"id": "O1", "amount": 15000}, {"id": "O2", "amount": 8000}, {"id": "O3", "amount": 22000}, {"id": "O4", "amount": 12000}]


def main(mode="over10000"):
    if mode == "total":
        print(len(ORDERS))
    else:
        print(len([o for o in ORDERS if o["amount"] > 10000]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "over10000")
