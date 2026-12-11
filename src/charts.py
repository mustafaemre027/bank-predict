"""Arayüzdeki grafiklerin Vega-Lite tanımları (st.vega_lite_chart ile çizilir).

Grafik verisi tanıma gömülür. Sayılar Türkçe biçimde (virgüllü) önceden yazılır, eksen etiketleri de aynı biçime çevrilir.
Renkler .streamlit/config.toml temasıyla uyumludur. Artıran/azaltan ayrımı mavi-kırmızı çiftiyle yapılır, renk körlüğünde de ayırt
edilir (yeşil-kırmızı çift bu yüzden kullanılmaz). Yazılar seri rengini değil metin rengini taşır.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from src.formatting import format_number, format_percent
from src.predict_service import DIRECTION_DECREASES, DIRECTION_INCREASES, Factor

INCREASE_COLOR = "#2370CD"
DECREASE_COLOR = "#DC2626"
SERIES_COLOR = "#2370CD"
REFERENCE_COLOR = "#64748B"
TEXT_COLOR = "#0F172A"
GRID_COLOR = "#E4E7EB"
PERCENT_POINT = 100
BAR_SIZE = 18
ROW_HEIGHT = 30
CORNER_RADIUS = 4
LABEL_OFFSET = 4
LINE_WIDTH = 2
REFERENCE_WIDTH = 1.5
REFERENCE_DASH = [6, 4]
CHART_HEIGHT = 280
# Streamlit grafiği kap genişliğine sığdırırken yüksekliğe eksenleri de katar, satır yüksekliğine eksen ve gösterge payı eklenir.
AXIS_ROOM = 64
LEGEND_ROOM = 36
LABEL_LIMIT = 280
# Çubuk ucundaki yazının sığması için eksen, veri aralığının bu oranı kadar genişletilir.
LABEL_ROOM_SHARE = 0.15
# 0,1 puanın altındaki etki yazıda "0,0" görünür, grafiğe alınmaz.
MIN_SHOWN_POINTS = 0.05
MODEL_SERIES = "Model sırasıyla"
RANDOM_SERIES = "Rastgele arama"
CURRENT_SUFFIX = " (şu an)"
# Vega eksen etiketlerindeki ondalık noktayı virgüle çevirir.
COMMA_LABELS = "replace(datum.label, '.', ',')"
PERCENT_LABELS = "'%' + replace(format(datum.value * 100, '.0f'), '.', ',')"

Spec = dict[str, Any]


def _signed(value: float, decimals: int) -> str:
    return f"{'+' if value > 0 else ''}{format_number(value, decimals)}"


def _base(rows: list[dict[str, Any]], height: int) -> Spec:
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "data": {"values": rows},
        "height": height,
        "config": {"axis": {"gridColor": GRID_COLOR, "labelColor": TEXT_COLOR, "titleColor": TEXT_COLOR, "labelLimit": LABEL_LIMIT}, "view": {"stroke": None}},
    }


def _padded_domain(values: list[float]) -> list[float]:
    """0'ı içeren ve iki yanda yazı payı bırakan eksen aralığı."""
    low, high = min([0.0, *values]), max([0.0, *values])
    room = (high - low) * LABEL_ROOM_SHARE
    return [low - room if low < 0 else 0.0, high + room if high > 0 else 0.0]


def _bar_end_layers(y: Spec, x: Spec, color: Spec, tooltip: list[Spec]) -> list[Spec]:
    """Pozitif ve negatif çubuklar ayrı katmanlarda çizilir: yalnızca veri ucu yuvarlatılır, değer yazısı çubuğun ucuna konur."""
    layers = []
    for condition, corners, align, offset in [
        ("datum.effect > 0", {"cornerRadiusTopRight": CORNER_RADIUS, "cornerRadiusBottomRight": CORNER_RADIUS}, "left", LABEL_OFFSET),
        ("datum.effect < 0", {"cornerRadiusTopLeft": CORNER_RADIUS, "cornerRadiusBottomLeft": CORNER_RADIUS}, "right", -LABEL_OFFSET),
    ]:
        layers.append({"transform": [{"filter": condition}], "mark": {"type": "bar", "size": BAR_SIZE, **corners}, "encoding": {"y": y, "x": x, "color": color, "tooltip": tooltip}})
        layers.append({
            "transform": [{"filter": condition}],
            "mark": {"type": "text", "align": align, "dx": offset, "color": TEXT_COLOR},
            "encoding": {"y": y, "x": x, "text": {"field": "label"}},
        })
    return layers


def visible_factors(factors: list[Factor]) -> list[Factor]:
    """Bir ondalıkla yazıldığında 0,0 puan görünecek kadar küçük etkiler gösterilmez. Yazı ve grafik aynı süzgeci kullanır."""
    return [factor for factor in factors if abs(factor.effect) * PERCENT_POINT >= MIN_SHOWN_POINTS]


def factor_chart(factors: list[Factor], labels: dict[str, str]) -> Spec:
    """Her değişkenin olasılığa etkisi (yüzde puan), mutlak etkiye göre sıralı yatay çubuklar. 0 çizgisi referanstır.

    Çubuklar iki katmanda çizildiği için sıra eksen alanıyla (domain) açıkça verilir, katmanlar aynı sırayı paylaşır.
    """
    rows = [
        {
            "feature": labels[factor.feature],
            "effect": factor.effect * PERCENT_POINT,
            "label": _signed(factor.effect * PERCENT_POINT, 1),
            "direction": factor.direction,
            "order": order,
            "tooltip": f"{format_number(abs(factor.effect) * PERCENT_POINT, 1)} puan {factor.direction}",
        }
        for order, factor in enumerate(visible_factors(factors))
    ]
    y = {"field": "feature", "type": "nominal", "title": None, "scale": {"domain": [row["feature"] for row in rows]}}
    x = {
        "field": "effect", "type": "quantitative", "title": "Olasılığa etkisi (yüzde puan)", "axis": {"labelExpr": COMMA_LABELS},
        "scale": {"domain": _padded_domain([row["effect"] for row in rows])},
    }
    color = {
        "field": "direction", "type": "nominal", "title": None,
        "scale": {"domain": [DIRECTION_INCREASES, DIRECTION_DECREASES], "range": [INCREASE_COLOR, DECREASE_COLOR]},
        "legend": {"orient": "top", "labelExpr": "'Olasılığı ' + datum.label"},
    }
    tooltip = [{"field": "feature", "title": "Değişken"}, {"field": "tooltip", "title": "Etki"}]
    zero = {"mark": {"type": "rule", "color": REFERENCE_COLOR, "strokeWidth": REFERENCE_WIDTH}, "encoding": {"x": {"datum": 0}}}
    return {**_base(rows, len(rows) * ROW_HEIGHT + AXIS_ROOM + LEGEND_ROOM), "layer": [*_bar_end_layers(y, x, color, tooltip), zero]}


def what_if_chart(probabilities: list[tuple[Any, float]], current: Any, value_labels: dict[Any, str], threshold: float) -> Spec:
    """Tek bir bilgi değiştirildiğinde kabul olasılığı. Müşterinin şu anki değeri etiketle belirtilir, karar eşiği kesikli çizgidir."""
    rows = [
        {"value": value_labels.get(value, str(value)) + (CURRENT_SUFFIX if value == current else ""), "probability": probability, "label": format_percent(probability, 1), "order": order}
        for order, (value, probability) in enumerate(probabilities)
    ]
    y = {"field": "value", "type": "nominal", "title": None, "scale": {"domain": [row["value"] for row in rows]}}
    x = {
        "field": "probability", "type": "quantitative", "title": "Kabul olasılığı", "axis": {"labelExpr": PERCENT_LABELS},
        "scale": {"domain": _padded_domain([*(row["probability"] for row in rows), threshold])},
    }
    tooltip = [{"field": "value", "title": "Değer"}, {"field": "label", "title": "Kabul olasılığı"}]
    bars = {"mark": {"type": "bar", "size": BAR_SIZE, "color": SERIES_COLOR, "cornerRadiusTopRight": CORNER_RADIUS, "cornerRadiusBottomRight": CORNER_RADIUS}, "encoding": {"y": y, "x": x, "tooltip": tooltip}}
    values = {"mark": {"type": "text", "align": "left", "dx": LABEL_OFFSET, "color": TEXT_COLOR}, "encoding": {"y": y, "x": x, "text": {"field": "label"}}}
    reference = {
        "data": {"values": [{"threshold": threshold, "label": f"Eşik {format_percent(threshold, 1)}"}]},
        "layer": [
            {"mark": {"type": "rule", "color": REFERENCE_COLOR, "strokeWidth": REFERENCE_WIDTH, "strokeDash": REFERENCE_DASH}, "encoding": {"x": {"field": "threshold", "type": "quantitative"}}},
            # Eşik yazısı çubukların üstüne binmemesi için çizim alanının üstüne yazılır.
            {"mark": {"type": "text", "align": "center", "baseline": "bottom", "dy": -LABEL_OFFSET, "y": 0, "color": REFERENCE_COLOR}, "encoding": {"x": {"field": "threshold", "type": "quantitative"}, "text": {"field": "label"}}},
        ],
    }
    return {**_base(rows, len(rows) * ROW_HEIGHT + AXIS_ROOM + LEGEND_ROOM), "layer": [bars, values, reference]}


def campaign_chart(curve: pd.DataFrame, call_count: int) -> Spec:
    """Aranan müşteri sayısına göre beklenen kabul: model sırasıyla ve rastgele arama. Seçilen arama sayısı dikey çizgidir.

    Fare grafiğin üzerinde gezdirildiğinde en yakın noktadaki iki değer ipucunda gösterilir.
    """
    rows = [
        {"call_count": int(point.call_count), "series": series, "expected": float(getattr(point, column))}
        for point in curve.itertuples()
        for series, column in [(MODEL_SERIES, "model"), (RANDOM_SERIES, "random")]
    ]
    hover_rows = [
        {"call_count": int(point.call_count), "count_text": format_number(point.call_count), "model_text": format_number(point.model, 1), "random_text": format_number(point.random, 1)}
        for point in curve.itertuples()
    ]
    x = {"field": "call_count", "type": "quantitative", "title": "Aranan müşteri sayısı (olasılığa göre sıralı)", "axis": {"labelExpr": COMMA_LABELS, "tickMinStep": 1}}
    lines = {
        "mark": {"type": "line", "strokeWidth": LINE_WIDTH, "strokeCap": "round", "strokeJoin": "round"},
        "encoding": {
            "x": x,
            "y": {"field": "expected", "type": "quantitative", "title": "Beklenen kabul sayısı", "axis": {"labelExpr": COMMA_LABELS}},
            "color": {"field": "series", "type": "nominal", "title": None, "scale": {"domain": [MODEL_SERIES, RANDOM_SERIES], "range": [SERIES_COLOR, REFERENCE_COLOR]}, "legend": {"orient": "top"}},
            "strokeDash": {"field": "series", "type": "nominal", "scale": {"domain": [MODEL_SERIES, RANDOM_SERIES], "range": [[1, 0], REFERENCE_DASH]}, "legend": None},
        },
    }
    hover = {
        "data": {"values": hover_rows},
        "params": [{"name": "hover", "select": {"type": "point", "fields": ["call_count"], "nearest": True, "on": "pointerover", "clear": "pointerout"}}],
        "mark": {"type": "rule", "color": REFERENCE_COLOR, "strokeWidth": 1},
        "encoding": {
            "x": {"field": "call_count", "type": "quantitative"},
            "opacity": {"condition": {"param": "hover", "empty": False, "value": 1}, "value": 0},
            "tooltip": [
                {"field": "count_text", "title": "Aranan müşteri"},
                {"field": "model_text", "title": f"Beklenen kabul ({MODEL_SERIES.lower()})"},
                {"field": "random_text", "title": f"Beklenen kabul ({RANDOM_SERIES.lower()})"},
            ],
        },
    }
    selected = {
        "data": {"values": [{"call_count": call_count, "label": f"Seçilen: {format_number(call_count)}"}]},
        "layer": [
            {"mark": {"type": "rule", "color": TEXT_COLOR, "strokeWidth": REFERENCE_WIDTH, "strokeDash": REFERENCE_DASH}, "encoding": {"x": {"field": "call_count", "type": "quantitative"}}},
            {"mark": {"type": "text", "align": "left", "baseline": "top", "dx": LABEL_OFFSET, "y": 0, "color": TEXT_COLOR}, "encoding": {"x": {"field": "call_count", "type": "quantitative"}, "text": {"field": "label"}}},
        ],
    }
    return {**_base(rows, CHART_HEIGHT), "layer": [lines, hover, selected]}


def importance_chart(importances: list[dict[str, Any]], labels: dict[str, str]) -> Spec:
    """Permutation importance: değişken karıştırılınca test PR-AUC'sindeki düşüş, büyükten küçüğe yatay çubuklar."""
    rows = [
        {
            "feature": labels.get(row["feature"], row["feature"]),
            "importance": row["importance_mean"],
            "label": format_number(row["importance_mean"], 3),
            "spread": f"± {format_number(row['importance_std'], 3)}",
            # Negatif (gürültü düzeyindeki) değerlerin yazısı da 0'ın sağından başlar, çubuğun üstüne binmez.
            "label_position": max(row["importance_mean"], 0),
            "rank": rank,
        }
        for rank, row in enumerate(importances, start=1)
    ]
    y = {"field": "feature", "type": "nominal", "title": None, "scale": {"domain": [row["feature"] for row in rows]}}
    x = {
        "field": "importance", "type": "quantitative", "title": "PR-AUC'deki düşüş (değişken karıştırılınca)", "axis": {"labelExpr": COMMA_LABELS},
        "scale": {"domain": _padded_domain([row["importance"] for row in rows])},
    }
    tooltip = [{"field": "feature", "title": "Değişken"}, {"field": "label", "title": "PR-AUC düşüşü"}, {"field": "spread", "title": "Standart sapma"}]
    bars = {"mark": {"type": "bar", "size": BAR_SIZE, "color": SERIES_COLOR, "cornerRadiusTopRight": CORNER_RADIUS, "cornerRadiusBottomRight": CORNER_RADIUS}, "encoding": {"y": y, "x": x, "tooltip": tooltip}}
    values = {"mark": {"type": "text", "align": "left", "dx": LABEL_OFFSET, "color": TEXT_COLOR}, "encoding": {"y": y, "x": {**x, "field": "label_position"}, "text": {"field": "label"}}}
    return {**_base(rows, len(rows) * ROW_HEIGHT + AXIS_ROOM), "layer": [bars, values]}


__all__ = ["campaign_chart", "factor_chart", "importance_chart", "what_if_chart"]
