"""Temporary interface fixtures only. Never ship their weights."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from ml.train import MODEL, SPLITS, extract, fit, index
from server import research, voice


class ResearchTests(unittest.TestCase):
    def test_overlap(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for i, k in enumerate(SPLITS):
                clip = f"110001100{i}.avi"
                (root / clip).touch()
                (root / (k + "Labels.csv")).write_text(
                    "ClipID,Boredom,Engagement,Confusion,Frustration \n"
                    + clip
                    + ",1,2,3,1\n"
                )
            with self.assertRaisesRegex(ValueError, "overlap"):
                index(root)

    def test_export(self):
        x = np.repeat(np.arange(4) / 4, 30).reshape(4, 30)
        y = np.tile(np.arange(4)[:, None], (1, 4))
        with patch("builtins.print"):
            model, _report = fit({k: (x, y, {}) for k in SPLITS})
        with (
            TemporaryDirectory() as d,
            patch.object(voice, "MODEL_DIR", Path(d) / "models"),
        ):
            path = Path(d) / "active" / "research.json"
            path.parent.mkdir()
            path.write_text(json.dumps(model))
            voice.behavior_model.cache_clear()
            self.addCleanup(voice.behavior_model.cache_clear)
            self.assertEqual(voice.analyze({})[0], "insufficient_windows")
            for i in range(4):
                self.assertEqual(
                    voice.predict({"windows": [x[i].tolist()]}),
                    dict.fromkeys(research.TARGETS, i),
                )
            model["shapes"] = []
            path.write_text(json.dumps(model))
            voice.behavior_model.cache_clear()
            with self.assertLogs(level="ERROR"):
                self.assertEqual(voice.behavior_model()[0], "load_error")

    def test_extract(self):
        import av
        import matplotlib
        import mediapipe as mp

        image = Path(matplotlib.get_data_path()) / "sample_data/grace_hopper.jpg"
        with av.open(str(image)) as f:
            frame = next(f.decode(video=0))
        opts = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
            output_face_blendshapes=True,
        )
        with (
            TemporaryDirectory() as d,
            mp.tasks.vision.FaceLandmarker.create_from_options(opts) as detector,
        ):
            path = Path(d) / "test.avi"
            with av.open(str(path), "w") as out:
                stream = out.add_stream("mpeg4", rate=4)
                stream.width, stream.height = frame.width, frame.height
                for n in range(40):
                    frame.pts = n
                    frame.time_base = __import__("fractions").Fraction(1, 4)
                    out.mux(stream.encode(frame))
                out.mux(stream.encode())
            self.assertEqual(len(extract(path, detector, mp)), 30)
