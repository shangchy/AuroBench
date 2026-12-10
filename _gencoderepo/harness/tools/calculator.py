import sys


def main():
    a = float(sys.argv[1])
    op = sys.argv[2]
    b = float(sys.argv[3])
    r = {"+": a + b, "-": a - b, "x": a * b, "*": a * b, "/": a / b}.get(op, a + b)
    print(int(r) if float(r).is_integer() else r)


if __name__ == "__main__":
    main()
