"""Run from project root with python -m ml.train."""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
)
from sklearn.preprocessing import StandardScaler

from server.research import SHAPES, TARGETS, load, predict, summarize

ROOT = Path("ml/dataset")
MODEL = Path("ml/models/face_landmarker.task")
SPLITS = ("train", "validation", "test")


def index(root):
    files = [p for p in root.rglob("*") if p.is_file()]
    videos = {}
    for p in files:
        if p.suffix.lower() in (".avi", ".mp4") and not p.name.startswith("."):
            if p.stem in videos:
                raise ValueError(
                    f"Duplicate clip {p.name}. Keep only one extracted copy."
                )
            videos[p.stem] = p
    subjects = {}
    result = {}
    seen = set()
    for split in SPLITS:
        labels = [p for p in files if p.name.lower() == split + "labels.csv"]
        if len(labels) != 1:
            raise ValueError(f"Expected one {split.title()}Labels.csv under ml/dataset")
        rows = []
        with labels[0].open(encoding="utf-8-sig", newline="") as f:
            for raw in csv.DictReader(f):
                r = {k.strip().lower(): v.strip() for k, v in raw.items() if k and v}
                clip = Path(r["clipid"]).stem
                if clip in seen:
                    raise ValueError(f"Duplicate clip {clip}")
                seen.add(clip)
                if len(clip) < 7 or not clip.isdigit():
                    raise ValueError(f"Invalid DAiSEE clip {clip}")
                person = clip[:6]
                if subjects.setdefault(person, split) != split:
                    raise ValueError(f"Participant overlap for {person}")
                y = [int(r[k]) for k in TARGETS]
                if any(i not in range(4) for i in y):
                    raise ValueError("Expected labels 0 to 3")
                rows.append((videos.get(clip), y, person))
        if not any(p for p, _, _ in rows):
            raise ValueError(
                f"No matching {split} videos. Extract the original clips under ml/dataset."
            )
        result[split] = rows
    return result


def extract(path, detector, mp):
    import av

    rows = []
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        fps = float(stream.average_rate or 30)
        prev = -1
        for n, frame in enumerate(container.decode(stream)):
            slot = int(n * 4 / fps)
            if slot >= 40:
                break
            if slot == prev:
                continue
            prev = slot
            image = mp.Image(
                image_format=mp.ImageFormat.SRGB, data=frame.to_ndarray(format="rgb24")
            )
            found = detector.detect(image).face_blendshapes
            if found:
                values = {c.category_name: c.score for c in found[0]}
                rows.append([values[k] for k in SHAPES])
    return summarize(rows).tolist() if len(rows) >= 20 else None


def dataset(root):
    import av
    import mediapipe as mp

    groups = index(root)
    opts = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
        output_face_blendshapes=True,
    )
    cache = root / ".features-v1"
    cache.mkdir(exist_ok=True)
    data = {}
    with mp.tasks.vision.FaceLandmarker.create_from_options(opts) as detector:
        for split, rows in groups.items():
            x, y, ids = [], [], set()
            skipped = Counter()
            for n, (path, label, person) in enumerate(rows):
                if n % 20 == 0:
                    print(
                        split,
                        n,
                        "/",
                        len(rows),
                        "usable",
                        len(y),
                        dict(skipped),
                        flush=True,
                    )
                if not path:
                    skipped["missing"] += 1
                    continue
                st = path.stat()
                dest = cache / f"{path.stem}-{st.st_size}-{st.st_mtime_ns}.json"
                if dest.exists():
                    features = json.loads(dest.read_text())
                else:
                    try:
                        features = extract(path, detector, mp)
                    except (av.error.FFmpegError, IndexError):
                        skipped["decode_error"] += 1
                        continue
                    tmp = dest.with_suffix(".tmp")
                    tmp.write_text(json.dumps(features))
                    tmp.replace(dest)
                if features is None:
                    skipped["insufficient_face"] += 1
                    continue
                x.append(features)
                y.append(label)
                ids.add(person)
            if len(ids) < 2:
                raise ValueError(
                    f"Too few usable participants in {split}. Check extraction and video files."
                )
            data[split] = (
                np.array(x),
                np.array(y),
                {"usable": len(x), "participants": len(ids), "skipped": dict(skipped)},
            )
    return data


def score(y, p):
    return {
        "accuracy": float(accuracy_score(y, p)),
        "balanced_accuracy": float(balanced_accuracy_score(y, p)),
        "macro_f1": float(
            f1_score(y, p, labels=range(4), average="macro", zero_division=0)
        ),
        "confusion": confusion_matrix(y, p, labels=range(4)).tolist(),
    }


def fit(data):
    x, y, _ = data["train"]
    vx, vy, _ = data["validation"]
    tx, ty, _ = data["test"]
    scaler = StandardScaler().fit(x)
    model = {"schema": 1, "shapes": SHAPES, "heads": {}}
    report = {"splits": {k: v[2] for k, v in data.items()}, "results": {}}
    for i, key in enumerate(TARGETS):
        counts = np.bincount(y[:, i], minlength=4)
        if min(counts) == 0:
            raise ValueError(
                f"{key} missing training classes {counts}. Supply complete labelled clips."
            )
        candidates = []
        for strength in (0.01, 0.1, 1):
            for mode in (None, "balanced"):
                clf = LogisticRegression(
                    C=strength, class_weight=mode, max_iter=2000
                ).fit(scaler.transform(x), y[:, i])
                metrics = score(vy[:, i], clf.predict(scaler.transform(vx)))
                candidates.append((metrics["macro_f1"], clf))
        best, clf = max(candidates, key=lambda pair: pair[0])
        w = clf.coef_ / scaler.scale_
        model["heads"][key] = np.c_[w, clf.intercept_ - w @ scaler.mean_].tolist()
        test = score(ty[:, i], clf.predict(scaler.transform(tx)))
        baseline = score(ty[:, i], np.full(len(tx), counts.argmax()))
        report["results"][key] = {
            "counts": {
                k: np.bincount(v[1][:, i], minlength=4).tolist()
                for k, v in data.items()
            },
            "C": clf.C,
            "class_weight": clf.class_weight,
            "validation_macro_f1": best,
            "test": test,
            "majority": baseline,
        }
        print(
            key,
            "test macro F1",
            round(test["macro_f1"], 4),
            "majority baseline",
            round(baseline["macro_f1"], 4),
        )
        if test["macro_f1"] <= baseline["macro_f1"]:
            print("WARNING: no improvement over baseline for", key)
    return model, report


if __name__ == "__main__":
    print("Indexing DAiSEE under ml/dataset ...", flush=True)
    data = dataset(ROOT)
    model, report = fit(data)
    tmp = ROOT / "candidate.tmp"
    tmp.write_text(json.dumps(model, allow_nan=False))
    predict(load(tmp), data["test"][0][:1])
    (ROOT / "evaluation.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    tmp.replace(ROOT / "candidate.json")
    print(
        "Finished. Review ml/dataset/evaluation.json before enabling local research mode."
    )
