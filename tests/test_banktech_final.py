"""Yerel arayüzün proje servisleriyle uyumu."""
from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location

import pytest

from src.config import PROJECT_ROOT
from src.predict_service import predict_customer
from tests.test_predict_service import PREDICT_CUSTOMER, make_bundle


@pytest.fixture(scope="module")
def app():
    spec = spec_from_file_location("banktech", PROJECT_ROOT / "BankTech-Final" / "baslat.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    module.bundle = make_bundle()
    return module


def test_prediction_and_scenarios(app):
    info = app.dispatch("/api/session", {})
    result = app.dispatch("/api/predict", PREDICT_CUSTOMER)
    assert result["threshold"] == info["threshold"] == app.bundle.threshold
    assert result["p"] == pytest.approx(predict_customer(PREDICT_CUSTOMER, app.bundle).probability)
    assert len(result["c"]) == 3
    assert len(result["a"]) == 5


def test_batch_keeps_source_order_and_invalid_rows(app):
    low = dict(PREDICT_CUSTOMER, poutcome="failure")
    first, invalid, last = app.dispatch("/api/batch", [low, {}, PREDICT_CUSTOMER])
    assert first["p"] == pytest.approx(predict_customer(low, app.bundle).probability)
    assert "error" in invalid and "p" not in invalid
    assert last["p"] > first["p"]


@pytest.mark.parametrize("rows", [[], [{}] * 2001, None])
def test_batch_size(app, rows):
    with pytest.raises(ValueError, match="2000"):
        app.dispatch("/api/batch", rows)


def test_unknown_route(app):
    with pytest.raises(ValueError, match="Bilinmeyen"):
        app.dispatch("/api/unknown", {})


def test_mismatched_report(app, monkeypatch):
    monkeypatch.setattr(app, "bundle", replace(app.bundle, threshold=0.99))
    with pytest.raises(app.InputProblem, match="eşikleri farklı"):
        app.dispatch("/api/report", {})
