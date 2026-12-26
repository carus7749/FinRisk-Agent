"""Small, manually paraphrased research index. Never used as lending rules."""
from functools import lru_cache
import re
from retrieval import build_index

URL = "https://www.mas.gov.sg/-/media/mas/regulations-and-financial-stability/regulatory-and-supervisory-framework/risk-management/credit-risk.pdf"
NOTES = {
    "3.7.1": "Set exposure limits for individual borrowers and linked groups of obligors.",
    "3.7.2": "Control concentration risk with industry, sector and geographic limits.",
    "3.7.3": "Revisit credit limits periodically as borrower strength and economic conditions change.",
    "3.8.2": "Monitor and report related party lending and loan write-offs.",
    "4.3.1": "Track individual loans using defined credit condition indicators.",
    "4.4.1": "Use regular credit reviews to check compliance with lending policy.",
    "4.5.1": "Include off-balance sheet exposures in asset classification and grading procedures.",
    "4.5.3": "Define how internal ratings map to regulatory loan grades when linked.",
    "4.5.4": "Value collateral appropriately when estimating recovery for provisioning.",
    "4.6.1": "Use monitoring and grading to identify problem loans early.",
    "4.10.4": "Stress scenarios should consider country risk, transfer risk and significant concentrations.",
    "4.10.5": "Document the stress testing policy for approval by the board and senior management.",
}
WORDS = {"压力测试":"stress testing", "审批":"approval", "批准":"approval", "情景":"scenarios",
         "抵押品":"collateral", "拨备":"provisioning", "关联方":"related party",
         "限额":"limits", "行业":"industry", "表外":"off balance sheet", "内部评级":"internal ratings",
         "问题贷款":"problem loans", "集中度":"concentration", "国家风险":"country risk"}


@lru_cache(1)
def corpus():
    return build_index([dict(id="MAS-"+k, section=k, text=v, url=URL)
                        for k,v in NOTES.items()])


@lru_cache(1)
def embeddings():
    from neural import predict
    return predict("encoder",list(NOTES.values()))


def lookup(question, mode):
    from neural import rank_docs
    clause = re.fullmatch(r"(?:MAS-)?(\d+\.\d+\.\d+)",question.strip(),re.I)
    if clause:
        return [d for d in corpus()[0] if d["section"] == clause[1]]
    for zh,en in WORDS.items():
        question = question.replace(zh," "+en+" ")
    q = re.sub("[^a-zA-Z ]"," ",question).strip()
    return rank_docs(q,mode,corpus(),embeddings,semantic_floor=0.30)
