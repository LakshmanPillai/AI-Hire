"""Fixtures exercise export and chart wiring only. No demo weights distributed."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ml.compare import StandardScaler, algorithms, cached, compare, export, proba
from ml.train import SPLITS
from server.research import TARGETS, compile_head, load, predict, probabilities


class CompareTests(unittest.TestCase):
    def test_parity(self):
        rng = np.random.default_rng(12)
        x = rng.random((400, 30))
        y = np.arange(400) % 4
        s = StandardScaler().fit(x)
        for kind, _, clf in algorithms():
            with self.subTest(kind=kind):
                a = s.transform(x) if kind == "Logistic" else x
                clf.fit(a, y)
                compiled = compile_head(export(kind, clf, s))
                np.testing.assert_allclose(
                    probabilities(compiled, x), proba(kind, clf, a), atol=2e-6
                )

    def test_cached(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            dest = root / "out"
            dest.mkdir()
            rng = np.random.default_rng(33)
            cache = root / ".features-v1"
            cache.mkdir()
            old = {
                "splits": {},
                "results": {
                    k: {"counts": {}, "test": {"accuracy": 0.25, "macro_f1": 0.1}}
                    for k in TARGETS
                },
            }
            for j, split in enumerate(SPLITS):
                lines = ["ClipID,Boredom,Engagement,Confusion,Frustration"]
                for n in range(120):
                    clip = f"{j + 1}1000{n % 2}{n:04}"
                    p = root / (clip + ".avi")
                    p.touch()
                    lines.append(p.name + ("," + str(n % 4)) * 4)
                    f = cache / f"{clip}-0-{p.stat().st_mtime_ns}.json"
                    f.write_text(json.dumps(rng.random(30).tolist()))
                (root / (split.title() + "Labels.csv")).write_text("\n".join(lines))
                old["splits"][split] = {"usable": 120, "participants": 2, "skipped": {}}
                for k in TARGETS:
                    old["results"][k]["counts"][split] = [30] * 4
            (root / "evaluation.json").write_text(json.dumps(old))
            with patch("builtins.print"):
                data, old = cached(root)
                report = compare(data, old, dest)
                f.unlink()
                with self.assertRaisesRegex(ValueError, "Missing exact cache"):
                    cached(root)
            self.assertEqual(len(list(dest.glob("*.png"))), 4)
            self.assertTrue((dest / "report.pdf").is_file())
            model = load(dest / "candidate.json")
            self.assertEqual(set(predict(model, data["test"][0][:2])), set(TARGETS))
            for result in report["results"].values():
                self.assertEqual(len(result["candidates"]), 18)
                self.assertEqual(
                    result["selected"]["validation"]["macro_f1"],
                    max(c["validation"]["macro_f1"] for c in result["candidates"]),
                )
