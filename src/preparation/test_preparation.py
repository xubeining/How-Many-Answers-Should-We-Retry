"""Offline regression checks with synthetic inputs only."""
import unittest

if __package__:
    from . import prompts as p, grading as g
else:
    import prompts as p
    import grading as g


class Preparation(unittest.TestCase):
    def test_sampling(self):
        self.assertEqual(len(p.CAP), 9)
        args = ("ARC-Easy", "fixture", "Synthetic")
        greedy = p.completion_settings(*args)
        self.assertEqual((greedy["n_predict"], greedy["temperature"]), (64, 0))
        many = p.completion_settings(*args, sampled=True)
        self.assertEqual((many["seed"], many["n_cmpl"]), (2238293443, 5))
        self.assertEqual(greedy["prompt"], many["prompt"])

    def test_choices(self):
        self.assertEqual(g.choice_grade("**Answer: C**", "ABCD", "C"), 1)
        self.assertEqual(g.parse("B\nA", "ABC"), "")
        self.assertEqual(g.parse("B, A", "ABC"), "B")
        self.assertEqual(g.parse("H", "ABCDEFGHIJ", extended=True), "H")
        self.assertTrue(p.choice_prompt("?", "XY", ["one", "two"]).endswith("Y. two"))

    def test_output(self):
        prompt = p.make_prompt(p.CRUX, "# synthetic", "41")
        self.assertEqual(g.output_status(prompt, "[True, -4]"), (False, [True, -4]))
        self.assertTrue(g.output_status(prompt, "'f(41)'")[0])
        self.assertTrue(g.output_status(prompt, "sum([2, 5])")[0])
        self.assertTrue(g.score({"prompt": prompt, "gold": "(2,3)"}, "(2, 3)"))

    def test_input_formats(self):
        t = dict(table_names_original=["sample"], column_names_original=[[0, "a b"]],
                 primary_keys=[0], foreign_keys=[])
        self.assertIn('sample("a b"*)', p.sql_prompt("Spider", t, "?"))
        self.assertIn("Evidence: x", p.sql_prompt("BIRD", t, "?", "x"))
        fence = chr(96) * 3
        self.assertEqual(g.decode(f"{fence}py\n# sample\n{fence}\nextra"), "# sample")

    def test_screen(self):
        self.assertTrue(g.accept(True, False, .1, .7))
        self.assertFalse(g.accept(False, False, .5, .5))
        self.assertFalse(g.accept(False, False, .6, .4, equal_values=True))
        self.assertFalse(g.accept(True, True, .8, .1))
        self.assertEqual(g.paired_gains(0, 1, True, True), (1, 1))
        self.assertEqual(g.paired_gains(1, 0, True, False), (-1, 0))
        with self.assertRaises(ValueError):
            g.paired_gains(1, 0, True, True)

    def test_features(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("Optional NumPy features unavailable")
        if __package__:
            from . import features as f
        else:
            import features as f
        groups = [(i, i % 3) for i in range(12)]
        ids = f.strat(groups, 6)
        self.assertEqual(sorted(x % 3 for x in ids), [0, 0, 1, 1, 2, 2])
        self.assertEqual(f.strat(groups[::-1], 6), ids)
        self.assertEqual(f.token_features([{"logprob": -.5}])["nll_avg"], .5)


if __name__ == "__main__":
    unittest.main()
