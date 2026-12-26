"""Conservative bilingual checks for selected single-claim financial answers."""
import re

SCALES = {"million": r"\bmillions?\b|百万", "billion": r"\bbillions?\b|十亿",
          "thousand": r"\bthousands?\b|千", "percent": r"%|％|\bpercent\b"}
TRENDS = {"up": r"\b(rose|grew|increas\w*|rising)\b|增长|上升|增加",
          "down": r"\b(fell|declin\w*|decreas\w*|dropped)\b|减少|下降|下滑"}
METRICS = {"sales":r"\brevenues?\b|营收|营业收入",
           "operating":r"\boperating income\b|营业利润",
           "profit":r"\bnet income\b|净利润",
           "cash":r"\bcash flows?\b|现金流",
           "inventory":r"\binventor(y|ies)\b|存货|库存"}


def compatible(answer, quote):
    for group in (SCALES,TRENDS,METRICS):
        def tags(text):
            return {key for key, pattern in group.items() if re.search(pattern,text,re.I)}
        if not tags(answer) <= tags(quote):
            return False
    return True
