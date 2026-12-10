import sys

ORDERS = [{"id": "O1", "amount": 15000}, {"id": "O2", "amount": 8000}, {"id": "O3", "amount": 22000}, {"id": "O4", "amount": 12000}]

def main(sql=""):
    big = [o for o in ORDERS if o["amount"] > 10000]
    print(len(big))

if __name__ == "__main__":
    main()
