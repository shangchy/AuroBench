import sys

DICT = {"报价": "見積", "合同": "契約", "客户": "顧客", "发票": "請求書"}


def main(word):
    print(DICT.get(word, "（未知术语）"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "报价")
