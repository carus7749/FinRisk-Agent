"""Closed-format checks on the first six lines of the AI draft only."""
from decimal import Decimal, ROUND_HALF_UP
import re

LABELS = ("公司","期间","流动资产","流动负债","流动比率","状态")
FORMAT = ("前六行逐行输出下列标签及对应值，每行格式为 - 标签：值，禁止标题或加粗："
          "公司、期间、流动资产、流动负债、流动比率、状态。"
          "金额为整数加万元，流动比率四舍五入保留两位，状态只写英文代码。"
          "后续另起段落给出局限及建议，不再重复事实字段。")


def mismatches(text, m):
    ratio = (Decimal(m["current_assets"]) / Decimal(m["current_liabilities"])).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)
    values = [m["company"], m["period"], str(m["current_assets"])+"万元",
              str(m["current_liabilities"])+"万元", ratio, m["status"]]
    errors = []
    for label, expected in zip(LABELS, values):
        matches = re.findall(r"(?m)^[ \t]*[-*]?[ \t]*"+label+r"[：:](.*)$", text)
        if len(matches) != 1:
            errors.append(label)
            continue
        value = matches[0].strip()
        if label in ("流动资产","流动负债"):
            value = re.sub(r"\s+万元$", "万元", value)
        if label == "流动比率" and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",value):
            value = Decimal(value)
        if label == "状态":
            suffix = "（需人工复核）" if expected == "review_required" else "（未触发）"
            value = value.removesuffix(suffix)
        if value != expected:
            errors.append(label)
    return errors
