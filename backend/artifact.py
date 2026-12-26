"""Portable representation of the fitted median imputer and regression tree."""
import json
import math
import struct
from pathlib import Path

from air_quality import FEATURES

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "artifacts" / "airwise.json"
VERSION = 1


def estimate(model, values):
    # sklearn casts the imputed matrix to float32 but stores double thresholds.
    row = [median if value is None else value
           for value, median in zip(values, model["medians"], strict=True)]
    row = struct.unpack("<7f", struct.pack("<7f", *row))
    nodes = model["nodes"]
    index = 0
    while True:
        feature, threshold, left, right, value = nodes[index]
        if left == -1:
            return value
        index = left if row[feature] <= threshold else right


def load(path=DEFAULT):
    try:
        data = json.loads(path.read_bytes())
        if data["version"] != VERSION or data["summary"]["features"] != list(FEATURES):
            raise ValueError("incompatible version or features")
        summary = data["summary"]
        metrics = summary["metrics"]
        if not {"train_observations", "holdout_observations", "holdout_start",
                "holdout_end", "mae", "rmse", "r2", "evaluation"} <= metrics.keys():
            raise ValueError("incomplete metrics")
        if not summary["limitations"] or not summary["first_observation"] or not summary["latest_observation"]:
            raise ValueError("incomplete summary")
        model = data["model"]
        if len(model["medians"]) != len(FEATURES) or not all(map(math.isfinite, model["medians"])):
            raise ValueError("invalid imputer")
        nodes = model["nodes"]
        for i, (feature, threshold, left, right, value) in enumerate(nodes):
            if not all(type(n) is int for n in (feature, left, right)):
                raise ValueError("invalid node indices")
            if not math.isfinite(value) or not math.isfinite(threshold):
                raise ValueError("invalid numeric value")
            if left == right == -1:
                continue
            if not (0 <= feature < len(FEATURES) and i < left < len(nodes) and i < right < len(nodes)):
                raise ValueError("invalid tree")
        if not nodes or not data["history"] or sorted(data["history"]) != data["summary"]["cities"]:
            raise ValueError("missing tree or inconsistent city data")
        for points in data["history"].values():
            previous = ""
            for point in points:
                if point["month"] <= previous or not math.isfinite(point["mean_aqi"]) or point["observations"] < 1:
                    raise ValueError("invalid monthly observations")
                previous = point["month"]
        json.dumps(data, allow_nan=False)
        return data
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise RuntimeError(f"Cannot load {path}: {exc}. Run python backend/prepare.py first.") from exc
