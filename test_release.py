import json
import unittest
from collections import Counter
from pathlib import Path
from claim_checks import compatible
from release_eval import audit_gate, benchmark
from eval_policy import CASES


class ReleaseTests(unittest.TestCase):
    def test_split(self):
        cases = json.loads(Path("holdout.json").read_text())
        queries = {q for _,q in cases}
        self.assertEqual(len(queries),32)
        self.assertFalse(queries.intersection(q for q,_ in CASES))
        self.assertEqual(Counter(g for g,_ in cases if g), Counter(g for _,g in CASES))
        self.assertEqual(sum(g is None for g,_ in cases),8)

    def test_offline_gate(self):
        self.assertEqual(audit_gate(True)["unsupported_blocked"],12)
        audit = audit_gate()
        self.assertEqual(audit["unsupported_blocked"],24)
        self.assertEqual(audit["supported_accepted"],4)

    def test_chinese(self):
        quote = "Inventory fell by 8 million dollars."
        self.assertTrue(compatible("存货下降8百万美元",quote))
        for claim in ["库存增加8百万美元","营收下降8百万美元","库存下降8%"]:
            self.assertFalse(compatible(claim,quote))

    def test_denominators(self):
        r = benchmark("bm25",[["4.5.1","4.5.1"],["3.7.1","weather"],[None,"weather"]])
        self.assertEqual((r["n"],r["hit1"],r["mrr3"],r["abstained"]),(2,1,.5,1))
