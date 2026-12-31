import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from routing import route
KEYS = {"engine", "model", "mode", "review", "reason"}
NEON, XNEON, HELIUM = "gemini-4-neon-high", "gemini-4-neon-xhigh", "gemini-helium-xhigh"

class TestRoute(unittest.TestCase):
    def check(self, res, engine, model=None, mode=None, review=None):
        self.assertIsInstance(res, dict)
        self.assertEqual(set(res), KEYS)
        self.assertEqual((res["engine"], res["model"]), (engine, model))
        self.assertIn(res["mode"], {"direct", "lead", "brain"})
        self.assertTrue(mode is None or res["mode"] == mode)
        self.assertIsInstance(res["review"], bool)
        self.assertTrue(review is None or res["review"] is review)
        self.assertTrue(isinstance(res["reason"], str) and any("\u4e00" <= c <= "\u9fff" for c in res["reason"]))

    def test_mechanical_decision_coupled(self):
        self.check(route("mechanical"), "local", review=False)
        self.check(route("mechanical", "quality", "large", True, "high", []), "local", review=False)
        self.check(route("decision", "save", "small"), "astra")
        for k in ("implement", "process", "brain"):
            self.check(route(k, "save", "large", True), "astra")

    def test_brain_and_small(self):
        self.check(route("brain", "save", "small"), "agy", XNEON, "brain", False)
        for s in ("balanced", "quality"):
            for k in ("implement", "process", "test"):
                self.check(route(k, s, "small"), "astra")
        self.check(route("implement", "save", "small"), "agy", NEON, review=False)
        for k in ("process", "test"):
            self.check(route(k, "save", "small"), "agy", HELIUM, review=False)

    def test_models_and_review(self):
        for k in ("process", "test"):
            self.check(route(k), "agy", HELIUM, review=False)
            self.check(route(k, "quality", "large"), "agy", HELIUM, review=True)
        for k in ("implement", "research", "explore", "review"):
            self.check(route(k), "agy", NEON, review=False)
            self.check(route(k, "balanced", "large"), "agy", NEON, review=True)
            self.check(route(k, "quality", "medium"), "agy", NEON, review=False)
            self.check(route(k, "quality", "large"), "agy", XNEON, review=True)
            self.check(route(k, risk="high"), "agy", NEON, review=True)

    def test_available_no_auto_swap(self):
        self.check(route("implement", available=[NEON]), "agy", NEON)
        self.check(route("brain", available=[XNEON]), "agy", XNEON, "brain")
        self.check(route("implement", available=[XNEON, "dsh"]), "astra")
        self.check(route("process", available=[NEON]), "astra")
        self.check(route("implement", "quality", "large", available=[NEON]), "astra")
        self.check(route("brain", available=[NEON]), "astra")
        self.check(route("implement", available=[]), "astra")

    def test_invalid_arguments(self):
        bad = [{"kind": "x"}, {"strategy": "x"}, {"size": "x"}, {"risk": "x"}, *({"coupled": v} for v in (1, 0, "true", None))]
        for kw in bad:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                route(**{"kind": "implement", **kw})
if __name__ == "__main__":
    unittest.main()
