import json

DATA = {"深圳": {"temp": 28, "desc": "晴"}, "北京": {"temp": 18, "desc": "多云"}, "上海": {"temp": 24, "desc": "小雨"}}

def main(city):
    print(json.dumps(DATA.get(city, {"temp": None, "desc": "未知城市"}), ensure_ascii=False))

if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "深圳")
