"""Data loading, chronological evaluation, and inference for the local AQI app."""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


FEATURES = ("PM2.5", "PM10", "NO", "NO2", "CO", "SO2", "O3")
EXPECTED_COLUMNS = ("City", "Date", *FEATURES, "AQI")
CATEGORY_LIMITS = (
    (50, "Good"),
    (100, "Satisfactory"),
    (200, "Moderate"),
    (300, "Poor"),
    (400, "Very Poor"),
    (500, "Severe"),
)


@dataclass(frozen=True)
class Observation:
    city: str
    observed_on: date
    pollutants: dict[str, float | None]
    aqi: float | None


class InputError(ValueError):
    """Raised when a prediction request contains invalid pollutant values."""


def parse_optional_number(value: str | None) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def load_observations(path: Path) -> list[Observation]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        missing = set(EXPECTED_COLUMNS).difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")

        observations: list[Observation] = []
        for row in reader:
            city = (row.get("City") or "").strip()
            raw_date = (row.get("Date") or "").strip()
            if not city or not raw_date:
                continue
            try:
                observed_on = date.fromisoformat(raw_date)
            except ValueError:
                continue
            pollutants = {name: parse_optional_number(row.get(name)) for name in FEATURES}
            aqi = parse_optional_number(row.get("AQI"))
            observations.append(Observation(city, observed_on, pollutants, aqi))
    if not observations:
        raise ValueError("Dataset contains no usable city/date observations.")
    return observations


def aqi_category(value: float) -> str:
    if not math.isfinite(value) or value < 0:
        raise InputError("AQI must be a finite, non-negative number.")
    for upper_bound, label in CATEGORY_LIMITS:
        if value <= upper_bound:
            return label
    return "Above CPCB scale"


def validate_pollutants(payload: Any) -> dict[str, float]:
    if not isinstance(payload, dict):
        raise InputError("Expected a JSON object with seven pollutant values.")
    missing = [feature for feature in FEATURES if feature not in payload]
    if missing:
        raise InputError(f"Missing pollutant values: {', '.join(missing)}.")
    if any(feature not in FEATURES for feature in payload):
        raise InputError("Only the seven documented pollutant inputs are accepted.")

    values: dict[str, float] = {}
    for feature in FEATURES:
        raw = payload[feature]
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise InputError(f"{feature} must be a number.")
        try:
            number = float(raw)
        except OverflowError as error:
            raise InputError(f"{feature} is outside the supported numeric range.") from error
        if not math.isfinite(number) or number < 0:
            raise InputError(f"{feature} must be finite and at least zero.")
        # sklearn trees convert inputs to float32 even when JSON numbers fit float64.
        if number > 3.4028234663852886e38:
            raise InputError(f"{feature} exceeds the model's numeric range.")
        values[feature] = number
    return values


def chronological_split(
    observations: list[Observation], holdout_fraction: float = 0.2
) -> tuple[list[Observation], list[Observation], date]:
    eligible = [row for row in observations if row.aqi is not None]
    dates = sorted({row.observed_on for row in eligible})
    if len(dates) < 2:
        raise ValueError("At least two distinct AQI observation dates are required.")
    if not 0 < holdout_fraction < 1:
        raise ValueError("Holdout fraction must be between zero and one.")
    split_index = max(1, min(len(dates) - 1, int(len(dates) * (1 - holdout_fraction))))
    holdout_start = dates[split_index]
    training = [row for row in eligible if row.observed_on < holdout_start]
    holdout = [row for row in eligible if row.observed_on >= holdout_start]
    return training, holdout, holdout_start


def monthly_history(
    observations: list[Observation], city: str
) -> list[dict[str, int | float | str]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in observations:
        if row.city == city and row.aqi is not None:
            grouped[row.observed_on.strftime("%Y-%m")].append(row.aqi)
    return [
        {
            "month": month,
            "mean_aqi": round(sum(values) / len(values), 1),
            "observations": len(values),
        }
        for month, values in sorted(grouped.items())
    ]


def fit_and_evaluate(observations: list[Observation]) -> tuple[Any, dict[str, Any]]:
    try:
        from sklearn.impute import SimpleImputer
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        from sklearn.pipeline import make_pipeline
        from sklearn.tree import DecisionTreeRegressor
    except ImportError as error:
        raise RuntimeError(
            "The ML backend needs scikit-learn. Install the packages in requirements.txt "
            "in your project virtual environment."
        ) from error

    training, holdout, holdout_start = chronological_split(observations)

    def matrix(rows: list[Observation]) -> list[list[float]]:
        return [
            [
                row.pollutants[feature]
                if row.pollutants[feature] is not None
                else math.nan
                for feature in FEATURES
            ]
            for row in rows
        ]

    model = make_pipeline(
        SimpleImputer(strategy="median"),
        DecisionTreeRegressor(max_depth=12, min_samples_leaf=8, random_state=42),
    )
    train_targets = [row.aqi for row in training]
    holdout_targets = [row.aqi for row in holdout]
    model.fit(matrix(training), train_targets)
    predicted = model.predict(matrix(holdout))
    metrics = {
        "train_observations": len(training),
        "holdout_observations": len(holdout),
        "holdout_start": holdout_start.isoformat(),
        "holdout_end": max(row.observed_on for row in holdout).isoformat(),
        "mae": round(float(mean_absolute_error(holdout_targets, predicted)), 2),
        "rmse": round(float(math.sqrt(mean_squared_error(holdout_targets, predicted))), 2),
        "r2": round(float(r2_score(holdout_targets, predicted)), 4),
        "evaluation": "Chronological holdout; imputation fitted on training observations only.",
    }
    return model, metrics
