import pandas as pd
import pytest

from src.campaign import expected_acceptance_curve
from src.charts import campaign_chart, factor_chart, importance_chart, visible_factors, what_if_chart
from src.predict_service import DIRECTION_DECREASES, DIRECTION_INCREASES, Factor

LABELS = {"poutcome": "Önceki sonuç", "month": "Ay", "age": "Yaş"}
FACTORS = [Factor("poutcome", DIRECTION_INCREASES, 0.25), Factor("month", DIRECTION_DECREASES, -0.051), Factor("age", DIRECTION_INCREASES, 0.004)]
NEGLIGIBLE = Factor("job", DIRECTION_INCREASES, 0.0004)


def chart_rows(spec: dict) -> list[dict]:
    return spec["data"]["values"]


def test_factor_chart_has_one_bar_per_factor_in_points_with_turkish_labels() -> None:
    rows = chart_rows(factor_chart(FACTORS, LABELS))

    assert [row["feature"] for row in rows] == ["Önceki sonuç", "Ay", "Yaş"]
    assert [row["effect"] for row in rows] == pytest.approx([25.0, -5.1, 0.4])
    assert [row["label"] for row in rows] == ["+25,0", "-5,1", "+0,4"]
    assert [row["direction"] for row in rows] == [DIRECTION_INCREASES, DIRECTION_DECREASES, DIRECTION_INCREASES]


def test_factor_chart_keeps_the_ranking_on_the_axis_and_leaves_room_for_labels() -> None:
    spec = factor_chart(FACTORS, LABELS)

    bars = spec["layer"][0]["encoding"]
    assert bars["y"]["scale"]["domain"] == ["Önceki sonuç", "Ay", "Yaş"]
    low, high = bars["x"]["scale"]["domain"]
    assert low < -5.1 and high > 25.0


def test_factor_chart_leaves_out_effects_that_round_to_zero() -> None:
    rows = chart_rows(factor_chart([*FACTORS, NEGLIGIBLE], {**LABELS, "job": "Meslek"}))

    assert "Meslek" not in [row["feature"] for row in rows]


def test_what_if_chart_marks_the_current_value_and_draws_the_threshold() -> None:
    spec = what_if_chart([("cellular", 0.31), ("unknown", 0.12)], current="cellular", value_labels={"cellular": "Cep", "unknown": "Bilinmiyor"}, threshold=0.24354)

    rows = chart_rows(spec)
    assert [row["value"] for row in rows] == ["Cep (şu an)", "Bilinmiyor"]
    assert [row["label"] for row in rows] == ["%31,0", "%12,0"]
    assert spec["layer"][-1]["data"]["values"] == [{"threshold": 0.24354, "label": "Eşik %24,4"}]
    assert spec["layer"][0]["encoding"]["x"]["scale"]["domain"][1] > 0.31


def test_campaign_chart_draws_both_series_and_the_selected_call_count() -> None:
    curve = expected_acceptance_curve(pd.Series([0.9, 0.5, 0.3, 0.1]))

    spec = campaign_chart(curve, call_count=2)

    rows = chart_rows(spec)
    assert {row["series"] for row in rows} == {"Model sırasıyla", "Rastgele arama"}
    assert spec["layer"][0]["encoding"]["x"]["axis"]["tickMinStep"] == 1
    assert len(rows) == 2 * len(curve)
    assert spec["layer"][-1]["data"]["values"][0]["call_count"] == 2


def test_importance_chart_keeps_the_ranking_and_formats_values() -> None:
    importances = [{"feature": "month", "importance_mean": 0.1188, "importance_std": 0.0063}, {"feature": "age", "importance_mean": 0.004, "importance_std": 0.001}]

    rows = chart_rows(importance_chart(importances, LABELS))

    assert [(row["feature"], row["rank"]) for row in rows] == [("Ay", 1), ("Yaş", 2)]
    assert [row["label"] for row in rows] == ["0,119", "0,004"]


def test_importance_labels_of_negative_values_start_at_zero() -> None:
    importances = [{"feature": "job", "importance_mean": -0.001, "importance_std": 0.001}]

    rows = chart_rows(importance_chart(importances, LABELS))

    assert rows[0]["label_position"] == 0


def test_visible_factors_drop_effects_that_round_to_zero_points() -> None:
    factors = [Factor("age", DIRECTION_INCREASES, 0.003), Factor("job", DIRECTION_DECREASES, -0.0004)]

    assert [factor.feature for factor in visible_factors(factors)] == ["age"]


def test_factor_chart_with_only_negligible_effects_has_no_rows() -> None:
    spec = factor_chart([Factor("age", DIRECTION_INCREASES, 1e-5)], {"age": "Yaş"})

    assert spec["data"]["values"] == []
