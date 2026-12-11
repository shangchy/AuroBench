# -*- coding: utf-8 -*-
"""生成「140 任务语料」真实内容（通用商务/技术题材），替换占位符。"""
import json
import os
from datetime import datetime, timezone

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend", "app", "data", "task_corpus_140.json")
_REAL_MANIFEST = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "_gencoderepo", "documents", "real_docs", "manifest.json"
)


def _real_docs():
    try:
        with open(_REAL_MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"extraction": []}

# bench 工作区绝对路径（代码/工具任务的 cwd）
GENCODE_ROOT = os.environ.get("GENCODE_REPO") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_gencoderepo")
CODE_REPO = os.path.join(GENCODE_ROOT, "code")
TOOL_REPO = os.path.join(GENCODE_ROOT, "tool")

# ============ 检索：通用商务/技术文档 + 问题 + 出典 ============
RETRIEVAL_DOCS = {
    "产品介绍": "云枢数据管理平台是面向企业客户的数据治理系统，2020 年上线，支持结构化与非结构化数据的统一管理，已服务超过 600 家企业客户。核心功能包括数据接入、数据质量、数据安全与数据服务。",
    "定价方案": "云枢数据管理平台提供三个版本：基础版（免费，10GB 存储）、专业版（299 元/月，100GB 存储 + 数据质量）、企业版（1999 元/月，无限存储 + 专属部署 + API 接入）。",
    "API 文档": "数据服务 API 端点 POST /v1/query，请求参数 sql（查询语句）、limit（返回条数）、timeout（超时秒数）。响应返回 rows 与 total。",
    "术语说明": "平台术语库支持最多 200 条业务术语，覆盖金融、制造、医疗等 12 个行业。术语在数据服务中优先匹配，保证口径一致。",
    "常见问题": "常见问题：支持哪些数据源？支持 MySQL、Oracle、PostgreSQL、Hive 四种。数据质量如何？专业版可达 98% 以上字段准确率。",
    "数据安全": "平台采用 AES-256 加密传输与存储，通过 ISO 27001 认证，符合 GDPR 要求，客户数据不用于模型训练。",
    "客户案例": "某汽车零部件企业接入平台后，数据治理效率提升 40%，数据口径不一致率从 8% 降至 1% 以下。",
    "版本发布": "v3.1 版本新增术语批量导入（CSV）、数据血缘分析、以及 API 限流配置三项能力。",
    "使用手册": "数据接入三步完成：第一步创建数据源（MySQL/Oracle），第二步配置同步任务，第三步查看数据质量报告。",
    "公司介绍": "云枢科技总部位于深圳，员工 300 人，2024 年营收 1.5 亿元，同比增长 20%，客户覆盖制造业、金融与医疗行业。",
}

RETRIEVAL_QA = [
    ("产品介绍", "平台支持哪些类型的数据统一管理？", ["结构化", "非结构化"], "产品介绍·第1段"),
    ("产品介绍", "平台服务了多少家企业客户？", ["600"], "产品介绍·第1段"),
    ("定价方案", "专业版每月价格是多少？", ["299"], "定价方案·第1段"),
    ("定价方案", "平台提供几个付费版本？", ["3", "三个"], "定价方案·第1段"),
    ("API 文档", "数据服务 API 的查询语句参数名是什么？", ["sql"], "API 文档·第1段"),
    ("API 文档", "数据服务 API 使用哪个 HTTP 方法与端点？", ["POST", "/v1/query"], "API 文档·第1段"),
    ("术语说明", "术语库最多支持多少条术语？", ["200"], "术语说明·第1段"),
    ("术语说明", "术语库覆盖多少个行业？", ["12"], "术语说明·第1段"),
    ("常见问题", "平台支持哪些数据源？", ["MySQL", "Oracle", "PostgreSQL", "Hive"], "常见问题·第1段"),
    ("常见问题", "专业版字段准确率可达多少？", ["98"], "常见问题·第1段"),
    ("数据安全", "平台采用什么加密标准？", ["AES-256"], "数据安全·第1段"),
    ("数据安全", "客户数据是否用于模型训练？", ["不"], "数据安全·第1段"),
    ("客户案例", "接入平台后数据治理效率提升多少？", ["40"], "客户案例·第1段"),
    ("客户案例", "数据口径不一致率从多少降至多少？", ["8", "1"], "客户案例·第1段"),
    ("版本发布", "v3.1 新增了哪三项能力？", ["术语批量导入", "数据血缘分析", "API 限流"], "版本发布·第1段"),
    ("版本发布", "术语批量导入支持什么文件格式？", ["CSV"], "版本发布·第1段"),
    ("使用手册", "数据接入需要几步完成？", ["三步", "3"], "使用手册·第1段"),
    ("使用手册", "数据接入第一步是什么？", ["创建数据源"], "使用手册·第1段"),
    ("公司介绍", "公司 2024 年营收是多少？", ["1.5"], "公司介绍·第1段"),
    ("公司介绍", "公司员工人数是多少？", ["300"], "公司介绍·第1段"),
]

# ============ 抽取：合同/发票/报价单 + 字段 ============
EXTRACTION_DOCS = [
    {
        "id": "软件开发服务合同-1",
        "text": "软件开发服务合同\n甲方：深圳市华信科技有限公司\n乙方：云枢软件有限公司\n合同金额：人民币 150,000 元\n签订日期：2024 年 3 月 15 日\n服务内容：软件开发服务，期限 12 个月。",
        "fields": {"公司名称": "深圳市华信科技有限公司", "合同金额": "150000", "签订日期": "3 月 15 日"},
    },
    {
        "id": "发票-1",
        "text": "增值税专用发票\n购买方：深圳市华信科技有限公司\n销售方：云枢软件有限公司\n金额：48,500 元\n发票日期：2024 年 6 月 30 日\n发票号码：440000123456",
        "fields": {"购买方": "深圳市华信科技有限公司", "金额": "48500", "发票日期": "6 月 30 日"},
    },
    {
        "id": "报价单-1",
        "text": "软件服务报价单\n客户：广州市联创机械有限公司\n报价有效期：30 天\n软件开发：800 元/人天\n技术支持：3000 元/天\n总预估：120,000 元",
        "fields": {"客户名称": "广州市联创机械有限公司", "软件开发单价": "800", "总预估": "120000"},
    },
    {
        "id": "软件开发服务合同-2",
        "text": "软件开发服务合同\n甲方：北京市星辰金融有限公司\n乙方：云枢软件有限公司\n合同金额：人民币 320,000 元\n签订日期：2024 年 9 月 1 日\n服务内容：金融系统开发，含定制开发。",
        "fields": {"公司名称": "北京市星辰金融有限公司", "合同金额": "320000", "签订日期": "9 月 1 日"},
    },
    {
        "id": "发票-2",
        "text": "增值税普通发票\n购买方：广州市联创机械有限公司\n销售方：云枢软件有限公司\n金额：12,800 元\n发票日期：2024 年 8 月 12 日\n发票号码：440000654321",
        "fields": {"购买方": "广州市联创机械有限公司", "金额": "12800", "发票日期": "8 月 12 日"},
    },
    {
        "id": "报价单-2",
        "text": "软件服务报价单\n客户：北京市星辰金融有限公司\n报价有效期：60 天\n软件开发：950 元/人天\n定制开发：50,000 元\n总预估：280,000 元",
        "fields": {"客户名称": "北京市星辰金融有限公司", "定制开发": "50000", "总预估": "280000"},
    },
    {
        "id": "采购订单-1",
        "text": "采购订单\n采购方：上海市宏图电子有限公司\n供应商：云枢软件有限公司\n订单金额：76,000 元\n下单日期：2024 年 5 月 20 日\n交付期限：2024 年 7 月 20 日",
        "fields": {"采购方": "上海市宏图电子有限公司", "订单金额": "76000", "交付期限": "7 月 20 日"},
    },
    {
        "id": "软件开发服务合同-3",
        "text": "软件开发服务合同\n甲方：杭州市蓝海医疗器械有限公司\n乙方：云枢软件有限公司\n合同金额：人民币 88,000 元\n签订日期：2024 年 4 月 8 日\n服务内容：医疗器械系统开发，含部署实施。",
        "fields": {"公司名称": "杭州市蓝海医疗器械有限公司", "合同金额": "88000", "签订日期": "4 月 8 日"},
    },
    {
        "id": "发票-3",
        "text": "增值税专用发票\n购买方：上海市宏图电子有限公司\n销售方：云枢软件有限公司\n金额：23,400 元\n发票日期：2024 年 7 月 15 日\n发票号码：440000789012",
        "fields": {"购买方": "上海市宏图电子有限公司", "金额": "23400", "发票日期": "7 月 15 日"},
    },
    {
        "id": "报价单-3",
        "text": "软件服务报价单\n客户：杭州市蓝海医疗器械有限公司\n报价有效期：45 天\n软件开发：900 元/人天\n部署实施：120 元/人时\n总预估：66,000 元",
        "fields": {"客户名称": "杭州市蓝海医疗器械有限公司", "部署实施单价": "120", "总预估": "66000"},
    },
    {
        "id": "采购订单-2",
        "text": "采购订单\n采购方：天津市华远汽车部件有限公司\n供应商：云枢软件有限公司\n订单金额：198,000 元\n下单日期：2024 年 10 月 1 日\n交付期限：2024 年 12 月 31 日",
        "fields": {"采购方": "天津市华远汽车部件有限公司", "订单金额": "198000", "交付期限": "12 月 31 日"},
    },
    {
        "id": "软件开发服务合同-4",
        "text": "软件开发服务合同\n甲方：成都市锦程软件有限公司\n乙方：云枢软件有限公司\n合同金额：人民币 55,000 元\n签订日期：2024 年 2 月 10 日\n服务内容：软件界面开发，含质量保障服务。",
        "fields": {"公司名称": "成都市锦程软件有限公司", "合同金额": "55000", "签订日期": "2 月 10 日"},
    },
    {
        "id": "发票-4",
        "text": "增值税普通发票\n购买方：天津市华远汽车部件有限公司\n销售方：云枢软件有限公司\n金额：56,700 元\n发票日期：2024 年 11 月 5 日\n发票号码：440000135790",
        "fields": {"购买方": "天津市华远汽车部件有限公司", "金额": "56700", "发票日期": "11 月 5 日"},
    },
    {
        "id": "报价单-4",
        "text": "软件服务报价单\n客户：成都市锦程软件有限公司\n报价有效期：30 天\n软件界面开发：750 元/人天\n质量保障服务：15,000 元\n总预估：42,000 元",
        "fields": {"客户名称": "成都市锦程软件有限公司", "软件界面开发单价": "750", "总预估": "42000"},
    },
    {
        "id": "采购订单-3",
        "text": "采购订单\n采购方：武汉市光谷半导体有限公司\n供应商：云枢软件有限公司\n订单金额：134,000 元\n下单日期：2024 年 11 月 18 日\n交付期限：2025 年 2 月 28 日",
        "fields": {"采购方": "武汉市光谷半导体有限公司", "订单金额": "134000", "交付期限": "2 月 28 日"},
    },
]

# ============ 代码：真实代码 + 失败测试 ============
CODE_TASKS = [
    ("num_words", "count_words", "统计字符串中单词数，忽略连续空格", "easy", "def count_words(text):\n    return len(text.split('  '))", "assert count_words('hello world') == 2"),
    ("num_sum", "sum_even", "返回列表中所有偶数之和", "easy", "def sum_even(nums):\n    return sum(nums)", "assert sum_even([1,2,3,4,5,6]) == 12"),
    ("num_max", "find_max", "返回列表中最大值，空列表返回 None", "easy", "def find_max(nums):\n    return nums[0]", "assert find_max([1,3,2]) == 3 and find_max([]) is None"),
    ("num_reverse", "reverse_words", "反转字符串中单词顺序", "easy", "def reverse_words(s):\n    return ' '.join(s.split()[:-1])", "assert reverse_words('hello world') == 'world hello'"),
    ("num_dedup", "dedupe", "去除列表中重复元素并保持顺序", "easy", "def dedupe(items):\n    return list(set(items))", "assert dedupe([3,1,2,1]) == [3,1,2]"),
    ("num_fib", "fib", "返回第 n 个斐波那契数（0 开始）", "easy", "def fib(n):\n    return n", "assert fib(10) == 55"),
    ("num_count", "count_char", "统计字符串中指定字符出现次数", "medium", "def count_char(s, ch):\n    return len(s) - len(s.replace(ch, 'a'))", "assert count_char('banana', 'a') == 3"),
    ("num_flatten", "flatten", "展平嵌套列表（一层）", "medium", "def flatten(lists):\n    return lists", "assert flatten([[1,2],[3,4]]) == [1,2,3,4]"),
    ("num_group", "group_by_len", "按字符串长度分组，返回字典", "medium", "def group_by_len(words):\n    return {}", "assert group_by_len(['a','bb','cc']) == {1:['a'],2:['bb','cc']}"),
    ("num_valid", "is_valid_email", "校验邮箱格式（含 @ 与 .）", "medium", "def is_valid_email(e):\n    return '@' in e and '.' in e.split('@')[0]", "assert is_valid_email('a@b.com') and not is_valid_email('ab.com')"),
    ("num_csv", "parse_csv", "解析 CSV 行（含引号转义）", "medium", "def parse_csv(line):\n    return line.split(',')", 'assert parse_csv(\'a,"b,c",d\') == ["a","b,c","d"]'),
    ("num_anagram", "is_anagram", "判断两个字符串是否为异位词", "medium", "def is_anagram(a, b):\n    return a == b", "assert is_anagram('listen','silent')"),
    ("num_roman", "to_roman", "将 1-3999 的整数转罗马数字", "medium", "def to_roman(n):\n    return 'I' * n", "assert to_roman(4) == 'IV'"),
    ("num_common", "longest_common_prefix", "求字符串数组的最长公共前缀", "medium", "def longest_common_prefix(strs):\n    return strs[0]", 'assert longest_common_prefix(["flower","flow","flight"]) == "fl"'),
    ("num_merge", "merge_intervals", "合并重叠区间", "hard", "def merge_intervals(intervals):\n    return intervals", "assert merge_intervals([[1,3],[2,6],[8,10]]) == [[1,6],[8,10]]"),
    ("num_spiral", "spiral_order", "按螺旋顺序遍历二维矩阵", "hard", "def spiral_order(matrix):\n    return matrix[0]", "assert spiral_order([[1,2],[3,4]]) == [1,2,4,3]"),
    ("num_lru", "lru_cache", "实现带容量的 LRU 缓存", "hard", "class LRUCache:\n    def get(self, k): return -1\n    def put(self, k, v): pass", "cache.put(1,1); assert cache.get(1) == 1"),
    ("num_balance", "is_balanced", "判断括号字符串是否平衡", "hard", "def is_balanced(s):\n    return s.count('(') == s.count(')')", "assert is_balanced('()[]{}') and not is_balanced('([)]')"),
    ("num_lcs", "lcs", "求两字符串最长公共子序列长度", "hard", "def lcs(a, b):\n    return 0", 'assert lcs("abcde","ace") == 3'),
    ("num_bst", "is_bst", "判断二叉树是否为二叉搜索树", "hard", "def is_bst(root):\n    return True", "assert is_bst(None)"),
]

# ============ 工具：多步 API + 文件操作 ============
TOOL_TASKS = [
    ("TO-01", "easy", "读取 data/numbers.txt（每行一个数字），求和后将结果写入 data/sum.txt"),
    ("TO-02", "easy", "读取 data/input.txt，统计行数，将行数写入 data/line_count.txt"),
    ("TO-03", "easy", "读取 data/words.txt，统计每个单词出现次数，写入 data/word_count.csv（word,count）"),
    ("TO-04", "easy", "创建目录 data/archive，将 data/logs/ 下的 .log 文件移动到 data/archive/"),
    ("TO-05", "easy", "读取 data/urls.txt，过滤出以 https 开头的行，写入 data/https_urls.txt"),
    ("TO-06", "easy", "读取 data/csv.csv，提取第 1 列所有值，写入 data/column1.txt"),
    ("TO-07", "medium", "调用 API GET /api/users 获取用户列表，提取用户名，写入 data/users.txt"),
    ("TO-08", "medium", "读取 data/orders.json，计算总金额，将结果写入 data/total.txt"),
    ("TO-09", "medium", "读取 data/text.txt，替换所有英文逗号为中文逗号，写回 data/text.txt"),
    ("TO-10", "medium", "读取 data/numbers.txt，计算平均值和中位数，写入 data/stats.json"),
    ("TO-11", "medium", "读取 data/employees.csv，筛选薪资大于 10000 的记录，写入 data/high_salary.csv"),
    ("TO-12", "medium", "调用 API POST /v1/translate 翻译 data/source.txt 为日语，写入 data/translated_ja.txt"),
    ("TO-13", "medium", "读取 data/logs/ 下所有 .log 文件，合并到一个 data/merged.log"),
    ("TO-14", "medium", "读取 data/records.jsonl，按 category 分组统计数量，写入 data/category_count.csv"),
    ("TO-15", "hard", "读取 data/products.csv，按价格降序排序，取前 5 条写入 data/top5.csv"),
    ("TO-16", "hard", "调用 API GET /api/orders?status=pending 获取待处理订单，提取订单号，写入 data/pending_orders.txt"),
    ("TO-17", "hard", "读取 data/raw.txt，去除空行与重复行，按字母序排序，写入 data/cleaned.txt"),
    ("TO-18", "hard", "读取 data/contacts.json，按姓名首字母分组，写入 data/contacts_by_letter.json"),
    ("TO-19", "hard", "读取 data/sales.csv，按月（列 date）汇总销售额，写入 data/monthly_sales.csv"),
    ("TO-20", "hard", "调用 API 分页获取 GET /api/logs（page 参数），合并所有页日志，写入 data/all_logs.txt"),
]

# ============ 翻译：日中翻译 + 术语 ============
TRANSLATION_TERMS = {
    "报价": "見積",
    "合同": "契約",
    "客户": "顧客",
    "发票": "請求書",
    "订单": "注文",
    "翻译": "翻訳",
    "系统": "システム",
    "准确率": "正確率",
    "术语库": "用語集",
    "翻译记忆": "翻訳メモリ",
}

TRANSLATION_SENTS = [
    ("easy", "请将这份报价单发送给客户。", "この見積書を顧客に送付してください。", ["見積", "顧客"]),
    ("easy", "合同自 2025 年 4 月 1 日起生效。", "契約は2025年4月1日から発効する。", ["契約", "2025", "4", "1"]),
    ("easy", "本系统支持中日英三种语言。", "本システムは中国語・日本語・英語の3言語に対応しています。", ["システム", "3"]),
    ("easy", "翻译准确率超过 98%。", "翻訳の正確率は98%を超えています。", ["翻訳", "98"]),
    ("easy", "发票金额为 48,500 元。", "請求書の金額は48,500元です。", ["請求書", "48500"]),
    ("easy", "客户于 2019 年开始合作。", "顧客とは2019年から取引を開始しました。", ["顧客", "2019"]),
    ("easy", "订单将在本周内发货。", "注文は今週中に出荷されます。", ["注文", "今週"]),
    ("easy", "术语库包含 200 条术语。", "用語集には200件の用語が含まれています。", ["用語集", "200"]),
    ("easy", "翻译记忆可复用历史译文。", "翻訳メモリは過去の訳文を再利用できます。", ["翻訳メモリ"]),
    ("easy", "请确认报价有效期。", "見積の有効期限をご確認ください。", ["見積"]),
    ("easy", "系统上线时间为 2023 年。", "システムのリリースは2023年です。", ["システム", "2023"]),
    ("easy", "发票日期为 2024 年 6 月 30 日。", "請求書の日付は2024年6月30日です。", ["請求書", "2024", "6", "30"]),
    ("easy", "客户数量超过 600 家。", "顧客数は600社を超えています。", ["顧客", "600"]),
    ("easy", "翻译服务按字数计费。", "翻訳サービスは文字数で課金されます。", ["翻訳"]),
    ("easy", "请尽快回复报价。", "見積について早急にご返信ください。", ["見積"]),
    ("medium", "关于贵公司的产品报价，我们将在本周内确认并回复。", "御社の製品見積につきまして、今週中に確認の上ご返信いたします。", ["見積", "今週"]),
    ("medium", "合同条款第 3 条规定了付款期限为 30 天。", "契約条項第3条では支払期限を30日と定めています。", ["契約", "3", "30"]),
    ("medium", "本系统的术语库覆盖 IT、金融、医疗等 12 个行业。", "本システムの用語集はIT・金融・医療など12業界をカバーしています。", ["用語集", "12"]),
    ("medium", "翻译记忆可减少重复翻译成本约 30%。", "翻訳メモリにより重複翻訳コストを約30%削減できます。", ["翻訳メモリ", "30"]),
    ("medium", "客户要求提供发票与合同副本。", "顧客は請求書と契約の写しの提供を求めています。", ["顧客", "請求書", "契約"]),
    ("medium", "订单金额为 76,000 元，含增值税。", "注文金額は76,000元で、消費税を含みます。", ["注文", "76000"]),
    ("medium", "系统已于 2023 年 1 月上线，支持 25 种语言。", "システムは2023年1月にリリースされ、25言語に対応しています。", ["システム", "2023", "25"]),
    ("medium", "请将翻译准确率控制在 98% 以上。", "翻訳の正確率を98%以上に維持してください。", ["翻訳", "98"]),
    ("medium", "报价有效期至 2024 年 12 月 31 日。", "見積の有効期限は2024年12月31日までです。", ["見積", "2024", "12", "31"]),
    ("medium", "术语库条目需保持行业术语一致。", "用語集のエントリは業界用語の一貫性を保つ必要があります。", ["用語集"]),
    ("medium", "客户已确认订单并安排付款。", "顧客は注文を確認し、支払いを手配しました。", ["顧客", "注文"]),
    ("medium", "翻译记忆支持模糊匹配与完全匹配。", "翻訳メモリはあいまい一致と完全一致に対応しています。", ["翻訳メモリ"]),
    ("medium", "发票号码为 440000123456。", "請求書番号は440000123456です。", ["請求書", "440000123456"]),
    ("medium", "系统提供 API 接口供客户集成。", "システムは顧客統合用のAPIインターフェースを提供します。", ["システム", "顧客"]),
    ("medium", "请在本周五前完成合同签署。", "今週金曜日までに契約を締結してください。", ["契約", "金曜"]),
    ("hard", "贵公司的报价比市场均价高出约 15%，请重新评估后于下周回复。", "御社の見積は市場平均より約15%高く、再評価の上、来週ご返信ください。", ["見積", "15", "来週"]),
    ("hard", "合同规定，客户需在收到发票后 30 日内付款，逾期按日 0.05% 计息。", "契約では、顧客は請求書受領後30日以内に支払うこととし、遅延時は日0.05%の利息が発生します。", ["契約", "請求書", "30", "0.05"]),
    ("hard", "本系统的翻译记忆可在跨项目场景下复用，平均降低重复翻译成本 30%。", "本システムの翻訳メモリはプロジェクト横断で再利用でき、重複翻訳コストを平均30%削減します。", ["翻訳メモリ", "30"]),
    ("hard", "术语库覆盖 12 个行业共 200 条术语，翻译时优先匹配以保证术语一致性。", "用語集は12業界・計200用語をカバーし、翻訳時に優先一致させて用語の一貫性を保ちます。", ["用語集", "12", "200"]),
    ("hard", "2024 年公司营收 1.5 亿元，同比增长 20%，其中翻译服务占比 70%。", "2024年の売上高は1.5億元で前年比20%増、うち翻訳サービスが70%を占めます。", ["1.5", "20", "70"]),
    ("hard", "请将订单与发票的金额核对一致，如有差异请在三个工作日内反馈。", "注文と請求書の金額を照合し、差異がある場合は3営業日以内にご連絡ください。", ["注文", "請求書", "3"]),
    ("hard", "客户要求在 48 小时内完成技术文档的中日互译并交付。", "顧客は技術文書の中日相互翻訳を48時間以内に完了・納品するよう求めています。", ["顧客", "48"]),
    ("hard", "系统的翻译准确率需达到 98% 以上，术语不一致率须低于 1%。", "システムの翻訳正確率は98%以上、用語の不整合率は1%未満である必要があります。", ["98", "1"]),
    ("hard", "请确认报价有效期，并在有效期届满前完成合同签署。", "見積の有効期限を確認し、有効期限満了前に契約を締結してください。", ["見積", "契約"]),
    ("hard", "翻译记忆支持完全匹配、模糊匹配与机器翻译三种复用方式。", "翻訳メモリは完全一致・あいまい一致・機械翻訳の3方式の再利用に対応しています。", ["翻訳メモリ", "3"]),
    ("hard", "发票总额 134,000 元，已包含增值税 6%。", "請求書の総額は134,000元で、消費税6%を含みます。", ["請求書", "134000", "6"]),
    ("hard", "客户来自制造业、金融与医疗三个行业，共 300 家企业。", "顧客は製造業・金融・医療の3業界にわたり、計300社です。", ["顧客", "300"]),
    ("hard", "系统将于 2025 年 1 月发布新版本，新增术语库批量导入功能。", "システムは2025年1月に新版をリリースし、用語集の一括インポート機能を追加します。", ["システム", "2025", "用語集"]),
    ("hard", "请在本周内完成报价，并将合同与发票一并提交。", "今週中に見積を完了し、契約と請求書を併せてご提出ください。", ["見積", "契約", "請求書"]),
    ("hard", "翻译准确率从 95% 提升至 98%，客户满意度提升 20%。", "翻訳正確率は95%から98%に向上し、顧客満足度は20%向上しました。", ["95", "98", "20"]),
    ("medium", "翻译服务覆盖 12 个行业。", "翻訳サービスは12業界をカバーしています。", ["翻訳", "12"]),
    ("medium", "客户反馈翻译质量良好。", "顧客から翻訳品質が良好とのフィードバックがありました。", ["顧客", "翻訳"]),
    ("medium", "请确认订单金额无误。", "注文金額に誤りがないかご確認ください。", ["注文"]),
    ("medium", "术语库需定期更新以保证一致性。", "用語集は一貫性を保つため定期的に更新する必要があります。", ["用語集"]),
    ("medium", "系统支持文件批量上传与翻译。", "システムはファイルの一括アップロードと翻訳に対応しています。", ["システム"]),
]


def _diff(n, i):
    e = round(n * 0.3)
    m = round(n * 0.4)
    return ["easy"] * e + ["medium"] * m + ["hard"] * (n - e - m)


def build():
    tasks = []
    # 检索 20：真实 Word 文档（documents/retrieval/M-01-xx.docx），每篇 2 问
    rdiff = _diff(20, 0)
    ri = 0
    for doc in _real_docs().get("retrieval", []):
        for _q, _exp in doc["qa"]:
            if ri >= 20:
                break
            tasks.append({
                "id": f"R-{ri+1:02d}", "case": "M-01", "type": "retrieval", "difficulty": rdiff[ri],
                "question": _q,
                "prompt": f"请阅读参考文件后回答问题，并给出出处（文件名+段落）。\n问题：{_q}",
                "files": [doc["file"]],
                "expected": _exp,
                "match": "any",
                "verify": [],
                "judge": "人评+抽查",
                "notes": f"真实文档 {doc['case']}",
            })
            ri += 1
    # 抽取 30：真实单据（发票 PDF / 合同 docx），每文档 2 字段，共 30
    xdiff = _diff(30, 0)
    xi = 0
    for doc in _real_docs().get("extraction", []):
        for fname, fval in doc["fields"]:
            if xi >= 30:
                break
            tasks.append({
                "id": f"X-{xi+1:02d}", "case": "M-02", "type": "extraction", "difficulty": xdiff[xi],
                "field_schema": {fname: "string"},
                "prompt": f"从参考文件（真实单据 {doc['case']}）中提取「{fname}」，输出 JSON（字段名:{fname}），不得缺项。",
                "files": [doc["file"]],
                "expected": {fname: fval},
                "verify": [],
                "judge": "自动比对",
                "notes": f"真实单据 {doc['case']}（{doc['kind']}）",
            })
            xi += 1
    # 代码 20（opencode harness + pytest bench）
    cdiff = _diff(20, 0)
    for i, (tid, fname, desc, diff, buggy_code, test) in enumerate(CODE_TASKS):
        tasks.append({
            "id": f"C-{i+1:02d}", "case": "M-03", "type": "code", "subtype": "bugfix", "difficulty": diff,
            "repo": os.path.join(CODE_REPO, tid),
            "prompt": f"修复 solution.py 中的 {fname} 函数，使 pytest 测试通过。",
            "command": ["opencode", "run", "{prompt}", "--format", "json", "--model", "litellm/{model}"],
            "cwd": os.path.join(CODE_REPO, tid),
            "verify": ["python", "-m", "pytest", "-q"],
            "regression": ["python", "-m", "pytest", "-q"],
            "forbid_paths": ["test_solution.py"],
            "timeout_min": 10,
            "judge": "自动（bench）",
            "notes": desc,
        })
    # 工具 20（opencode harness + verify_tool 校验）
    tdiff = _diff(20, 0)
    for i, (tid, diff, prompt) in enumerate(TOOL_TASKS):
        tasks.append({
            "id": f"TO-{i+1:02d}", "case": "M-04", "type": "tool", "difficulty": diff,
            "tools": "文件系统 + 数据文件（data/ 目录）+ mock API（127.0.0.1:9000）",
            "prompt": f"完成以下多步操作，最终产物需可自动校验：{prompt}",
            "command": ["opencode", "run", "{prompt}", "--format", "json", "--model", "litellm/{model}"],
            "cwd": TOOL_REPO,
            "verify": ["python", "scripts/verify_tool.py", tid],
            "timeout_min": 15,
            "judge": "自动校验产物",
            "notes": prompt,
        })
    # 翻译 50
    trdiff = _diff(50, 0)
    dims = (["terminology"] * 20) + (["number"] * 12) + (["politeness"] * 10) + (["consistency"] * 8)
    for i, (diff, src, tgt, terms) in enumerate(TRANSLATION_SENTS):
        tasks.append({
            "id": f"TR-{i+1:02d}", "case": "T-01~T-04", "type": "translation", "dimension": dims[i], "difficulty": diff,
            "source_doc": src,
            "glossary": {k: v for k, v in TRANSLATION_TERMS.items() if k in src},
            "prompt": f"将以下中文翻译为日语，术语按术语表翻译，数字与名称保持一致：\n{src}",
            "expected": terms,
            "verify": [],
            "judge": "自动比对 / 人评",
            "notes": f"参考译文：{tgt}",
        })

    return {
        "name": "140 任务语料（真实业务题材）",
        "version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "difficulty_policy": "easy:medium:hard = 3:4:3",
        "breakdown": {"retrieval": 20, "extraction": 30, "code": 20, "tool": 20, "translation": 50},
        "tasks": tasks,
    }


def main():
    corpus = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)
    by_type = {}
    by_diff = {}
    for t in corpus["tasks"]:
        by_type[t["type"]] = by_type.get(t["type"], 0) + 1
        by_diff[t["difficulty"]] = by_diff.get(t["difficulty"], 0) + 1
    print(f"生成 {len(corpus['tasks'])} 任务 -> {OUT}")
    print("类型:", by_type)
    print("难度:", by_diff)


if __name__ == "__main__":
    main()
