from retrieval import search,index

CASES = {
    "微软如何对冲外汇风险":"derivatives",
    "折旧费用是多少":"property-equipment",
    "商誉减值":"goodwill",
    "为什么有效税率下降":"income-taxes",
    "剩余履约义务":"unearned-revenue",
    "微软的股票回购计划":"stockholders-equity-2",
    "Operating leases":"leases",
    "Activision Blizzard acquisition":"business-combinations",
    "How is goodwill tested for impairment?":"goodwill",
    "foreign currency hedged":"derivatives",
    "effective tax rate decrease":"income-taxes",
    "Net cash from operations":"discussion-analysis",
}

if __name__ == "__main__":
    print(len(index()[0]),"chunks")
    hits=[]
    for q,gold in CASES.items():
        sections=[r["section"] for r in search(q)]
        hits.append(sections.index(gold)+1 if gold in sections else 0)
        print(q,hits[-1],sections[:1])
    print("Hit@1",hits.count(1),"Hit@3",sum(bool(r) for r in hits),"of",len(hits))
