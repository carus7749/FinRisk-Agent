import unittest
from pathlib import Path
import numpy as np
from neural import vectors, MODES, retrieve


@unittest.skipUnless(Path("data/neural/rerank-model_quantized.onnx").exists() and
                     Path("data/msft.html").exists(),"prepare annual report and weights")
class TestSearch(unittest.TestCase):
    def test_vectors(self):
        self.assertEqual(vectors().shape,(354,384))
        np.testing.assert_allclose(np.linalg.norm(vectors(),axis=1),1)

    def test_modes(self):
        for mode in MODES:
            self.assertFalse(retrieve("苹果公司2025商誉",mode))
            rows=retrieve("折旧费用是多少",mode)
            self.assertIn("property-equipment",[r["section"] for r in rows])
