"""Classic 1.4. Select on validation only, then evaluate the frozen exports."""

import json
from collections import Counter
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from ml.charts import charts
from ml.train import index, score
from server.research import SHAPES, TARGETS, WIDTH, load, probabilities


def cached(root):
    old = json.loads((root / "evaluation.json").read_text())
    cache = root / ".features-v1"
    if not cache.is_dir():
        raise ValueError("Missing 1.3 feature cache")
    data = {}
    for split, rows in index(root).items():
        x, y, ids = [], [], set()
        skipped = Counter()
        for n, (path, label, person) in enumerate(rows):
            if n % 250 == 0:
                print(split, n, "/", len(rows), flush=True)
            if not path:
                skipped["missing"] += 1
                continue
            st = path.stat()
            file = cache / f"{path.stem}-{st.st_size}-{st.st_mtime_ns}.json"
            if not file.exists():
                raise ValueError(
                    f"Missing exact cache for {path.name}. Use the original 1.3 dataset and timestamps."
                )
            row = json.loads(file.read_text())
            if row is None:
                skipped["insufficient_face"] += 1
                continue
            a = np.array(row, float)
            if a.shape != (WIDTH,) or not np.all((a >= 0) & (a <= 1)):
                raise ValueError(f"Invalid {file.name}")
            x.append(a)
            y.append(label)
            ids.add(person)
        meta = {"usable": len(x), "participants": len(ids), "skipped": dict(skipped)}
        if meta != old["splits"][split] or len(ids) < 2:
            raise ValueError(f"Split mismatch in {split}")
        y = np.asarray(y)
        for i, key in enumerate(TARGETS):
            if (
                np.bincount(y[:, i], minlength=4).tolist()
                != old["results"][key]["counts"][split]
            ):
                raise ValueError(f"Changed label counts for {split}/{key}")
        data[split] = (np.asarray(x), y, meta)
        print(split, meta, flush=True)
    return data, old


def export(kind, clf, scaler):
    if kind == "Logistic":
        w = clf.coef_ / scaler.scale_
        return {
            "kind": kind, "weights": np.c_[w, clf.intercept_ - w @ scaler.mean_].tolist()
        }
    nodes = []
    roots = []

    def add(tree, node, j):
        pos = len(nodes)
        nodes.append(None)
        if kind == "Forest":
            leaf = tree.children_left[node] < 0
            if leaf:
                v = tree.value[node, 0]
                value = v / v.sum()
            else:
                f, t, l, r = (
                    tree.feature[node],
                    tree.threshold[node],
                    tree.children_left[node],
                    tree.children_right[node],
                )
        elif kind == "XGBoost":
            a = tree[node]
            leaf = "leaf" in a
            if leaf:
                value = np.eye(4)[j % 4] * a["leaf"]
            else:
                f, t, l, r = (
                    int(a["split"][1:]),
                    float(np.float32(a["split_condition"])),
                    a["yes"],
                    a["no"],
                )
        else:
            leaf = "leaf_value" in node
            if leaf:
                value = np.eye(4)[j % 4] * node["leaf_value"]
            else:
                if node["decision_type"] != "<=":
                    raise ValueError("Unexpected split")
                f, t, l, r = (
                    node["split_feature"],
                    node["threshold"],
                    node["left_child"],
                    node["right_child"],
                )
        if leaf:
            nodes[pos] = [-1, 0, pos, pos, *value.tolist()]
        else:
            nodes[pos] = [
                int(f),
                float(t),
                add(tree, l, j),
                add(tree, r, j),
                0,
                0,
                0,
                0,
            ]
        return pos

    if kind == "Forest":
        for e in clf.estimators_:
            roots.append(add(e.tree_, 0, 0))
    elif kind == "LightGBM":
        for j, item in enumerate(clf.booster_.dump_model()["tree_info"]):
            roots.append(add(None, item["tree_structure"], j))
    else:
        for j, raw in enumerate(clf.get_booster().get_dump(dump_format="json")):
            stack = [json.loads(raw)]
            tree = {}
            while stack:
                a = stack.pop()
                tree[a["nodeid"]] = a
                stack.extend(a.get("children", []))
            roots.append(add(tree, 0, j))
    return {"kind": kind, "nodes": nodes, "roots": roots}


def algorithms():
    common = {"random_state": 42, "n_jobs": 2}
    for c in (0.01, 0.1, 1):
        yield "Logistic", f"C={c}", LogisticRegression(C=c, max_iter=2000)
    yield (
        "Forest",
        "depth 9",
        RandomForestClassifier(
            n_estimators=100, max_depth=9, min_samples_leaf=5, **common
        ),
    )
    yield (
        "XGBoost",
        "depth 4",
        XGBClassifier(
            n_estimators=70,
            max_depth=4,
            learning_rate=0.07,
            tree_method="hist",
            base_score=0.5,
            **common,
        ),
    )
    yield (
        "LightGBM",
        "15 leaves",
        LGBMClassifier(
            n_estimators=70,
            max_depth=6,
            num_leaves=15,
            learning_rate=0.07,
            verbosity=-1,
            **common,
        ),
    )


def metrics(y, p):
    result = score(y, p)
    per = precision_recall_fscore_support(y, p, labels=range(4), zero_division=0)
    for name, a in zip(("precision", "recall", "f1", "support"), per):
        result[name] = a.tolist()
        if name in ("precision", "recall"):
            result["macro_" + name] = float(a.mean())
    return result


def compare(data, old, dest):
    x, y, _ = data["train"]
    v, vy, _ = data["validation"]
    test, ty, _ = data["test"]
    scaler = StandardScaler().fit(x)
    model = {"schema": 2, "shapes": SHAPES, "heads": {}}
    report = {
        "splits": old["splits"],
        "selection": "Highest validation macro F1. First candidate wins ties.",
        "results": {},
    }
    winners = {}
    for i, key in enumerate(TARGETS):
        if len(np.unique(y[:, i])) != 4:
            raise ValueError(f"Missing training class for {key}")
        table = []
        best = -1
        for mode in ("none", "balanced", "sqrt"):
            weight = compute_sample_weight("balanced", y[:, i])
            if mode == "none":
                weight = np.ones(len(x))
            if mode == "sqrt":
                weight = np.sqrt(weight)
            weight /= weight.mean()
            for kind, params, clf in algorithms():
                print(key, kind, params, mode, flush=True)
                transform = scaler.transform if kind == "Logistic" else np.asarray
                clf.fit(transform(x), y[:, i], sample_weight=weight)
                pred = proba(kind, clf, transform(v)).argmax(axis=1)
                row = {
                    "algorithm": kind,
                    "settings": params,
                    "weight": mode,
                    "validation": metrics(vy[:, i], pred),
                }
                table.append(row)
                value = row["validation"]["macro_f1"]
                if value > best:
                    best = value
                    winners[key] = (kind, clf, transform, row)
        kind, clf, _, row = winners[key]
        print("Selected", key, kind, round(best, 4), flush=True)
        model["heads"][key] = export(kind, clf, scaler)
        report["results"][key] = {
            "selected": row, "candidates": table, "counts": old["results"][key]["counts"]
        }
    path = dest / "candidate.json"
    path.write_text(json.dumps(model, allow_nan=False))
    imported = load(path)
    for i, key in enumerate(TARGETS):
        kind, clf, transform, _ = winners[key]
        head = imported["heads"][key]
        for samples in (v, test):
            ref = proba(kind, clf, transform(samples))
            output = probabilities(head, samples)
            np.testing.assert_allclose(output, ref, atol=2e-6)
            np.testing.assert_array_equal(output.argmax(1), ref.argmax(1))
        result = report["results"][key]
        result["test"] = metrics(ty[:, i], output.argmax(1))
        result["majority"] = metrics(
            ty[:, i], np.full(len(test), np.bincount(y[:, i]).argmax())
        )
        result["classic13"] = old["results"][key]["test"]
        f = result["test"]["macro_f1"]
        result["delta_f1"] = f - result["classic13"]["macro_f1"]
        print(
            key,
            kind,
            "test macro F1",
            round(f, 4),
            "change from 1.3",
            round(result["delta_f1"], 4),
        )
    (dest / "evaluation.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    charts(report, dest)
    return report


def proba(kind, clf, x):
    return (
        clf.booster_.predict(x, num_threads=2)
        if kind == "LightGBM"
        else clf.predict_proba(x)
    )


if __name__ == "__main__":
    import tempfile

    print("Checking 1.3 cache and labels. No video decoding.", flush=True)
    data, old = cached(Path("ml/dataset"))
    out = Path("results")
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder)
        compare(data, old, tmp)
        for file in tmp.iterdir():
            file.replace(out / file.name)
    print("Completed. Review results/report.pdf before activation.")
