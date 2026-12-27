"""Local DAiSEE research model. No executable model deserialization."""

import json

import numpy as np

TARGETS = ("engagement", "boredom", "confusion", "frustration")
SHAPES = [
    "browDownLeft",
    "browDownRight",
    "browInnerUp",
    "eyeBlinkLeft",
    "eyeBlinkRight",
    "eyeLookDownLeft",
    "eyeLookDownRight",
    "eyeSquintLeft",
    "eyeSquintRight",
    "jawOpen",
    "mouthSmileLeft",
    "mouthSmileRight",
    "mouthFrownLeft",
    "mouthFrownRight",
    "mouthPucker",
]
WIDTH = 2 * len(SHAPES)


def summarize(rows):
    a = np.asarray(rows, dtype=float)
    if (
        a.ndim != 2
        or a.shape[1] != len(SHAPES)
        or not 20 <= len(a) <= 40
        or not np.all((a >= 0) & (a <= 1))
    ):
        raise ValueError("Invalid window")
    return np.r_[a.mean(axis=0), a.std(axis=0)]


def compile_head(head):
    kind = head["kind"]
    if kind == "Logistic":
        w = np.asarray(head["weights"], float)
        if w.shape != (4, WIDTH + 1) or not np.isfinite(w).all():
            raise ValueError("Invalid coefficients")
        return kind, w
    if kind not in ("Forest", "LightGBM", "XGBoost"):
        raise ValueError("Unsupported model")
    nodes = np.asarray(head["nodes"], float)
    roots = np.asarray(head["roots"], int)
    if (
        nodes.ndim != 2
        or nodes.shape[1] != 8
        or not np.isfinite(nodes).all()
        or roots.ndim != 1
        or not 1 <= len(roots) <= 512
    ):
        raise ValueError("Invalid forest")
    f, t, l, r = nodes[:, :4].T
    ids = np.arange(len(nodes))
    if not (
        np.all((roots >= 0) & (roots < len(nodes)))
        and np.all((f >= -1) & (f < WIDTH))
        and np.all((l >= ids) & (r >= ids) & (l < len(nodes)) & (r < len(nodes)))
        and np.all((f == -1) | ((l > ids) & (r > ids)))
    ):
        raise ValueError("Invalid tree index")
    return kind, (roots, f.astype(int), t, l.astype(int), r.astype(int), nodes[:, 4:])


def probabilities(compiled, x):
    kind, params = compiled
    if kind == "Logistic":
        logits = x @ params[:, :-1].T + params[:, -1]
    else:
        roots, feature, cut, left, right, values = params
        if kind != "LightGBM":
            x = x.astype(np.float32)
        idx = np.broadcast_to(roots, (len(x), len(roots)))
        rows = np.arange(len(x))[:, None]
        for _ in range(20):
            f = feature[idx]
            if (f == -1).all():
                break
            val = x[rows, f]
            take = val < cut[idx] if kind == "XGBoost" else val <= cut[idx]
            idx = np.where(take, left[idx], right[idx])
        else:
            raise ValueError("Tree exceeds depth limit")
        logits = values[idx].sum(axis=1)
        if kind == "Forest":
            return logits / len(roots)
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)


def load(path):
    model = json.loads(path.read_text())
    if (
        model["schema"] not in (1, 2)
        or model["shapes"] != SHAPES
        or set(model["heads"]) != set(TARGETS)
    ):
        raise ValueError("Unexpected model schema")
    for key, head in model["heads"].items():
        if model["schema"] == 1:
            head = {"kind": "Logistic", "weights": head}
        model["heads"][key] = compile_head(head)
    return model


def predict(model, windows):
    x = np.asarray(windows, dtype=float)
    if (
        x.ndim != 2
        or x.shape[1] != WIDTH
        or not 1 <= len(x) <= 360
        or not np.all((x >= 0) & (x <= 1))
    ):
        raise ValueError("Invalid measurements")
    return {
        key: int(probabilities(model["heads"][key], x).mean(axis=0).argmax())
        for key in TARGETS
    }
