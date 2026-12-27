import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from server import voice
import numpy as np


class BehaviorTests(unittest.TestCase):
    def test_silence(self):
        result = voice.speech_timing(np.zeros(32000, dtype=np.float32))
        self.assertEqual(result, dict(recordedMs=2000, speechMs=0))

    def test_model_states(self):
        try:
            import joblib
            import pandas as pd
            from sklearn.multioutput import MultiOutputClassifier
            from sklearn.ensemble import RandomForestClassifier
        except ImportError:
            self.skipTest("Optional behavior dependencies not installed")
        with TemporaryDirectory() as d, patch.object(voice, "MODEL_DIR", Path(d)):
            self.addCleanup(voice.behavior_model.cache_clear)
            voice.behavior_model.cache_clear()
            self.assertEqual(voice.behavior_model()[0], "missing_model")
            # Temporary interface fixture only. No trained file is distributed.
            values = pd.DataFrame([[i] * 5 for i in range(8)], columns=voice.FEATURES)
            clf = MultiOutputClassifier(
                RandomForestClassifier(n_estimators=2, random_state=42)
            )
            clf.fit(values, [[i % 4] * 4 for i in range(8)])
            joblib.dump(clf, Path(d) / "behavior_model.pkl")
            voice.behavior_model.cache_clear()
            self.assertEqual(voice.analyze(None)[0], "no_face_data")
            state, result = voice.analyze(values.iloc[1].to_dict())
            self.assertEqual(state, "ready")
            self.assertEqual(tuple(result), voice.TARGETS)
            joblib.dump(["bad"], Path(d) / "feature_columns.pkl")
            voice.behavior_model.cache_clear()
            self.assertEqual(voice.behavior_model()[0], "incompatible_columns")
