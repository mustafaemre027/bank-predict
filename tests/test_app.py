import json
import xml.etree.ElementTree as ElementTree
from dataclasses import replace

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import demo_data, model_store, predict_service
from src.campaign import plan_calls
from src.config import CSV_SEP, MODEL_PATH, PROJECT_ROOT
from src.formatting import format_number, format_percent
from src.modeling import XGBOOST
from src.predict_service import DIRECTION_INCREASES, Factor, predict_batch
from tests.test_predict_service import PREDICT_CUSTOMER, make_bundle

APP_PATH = str(PROJECT_ROOT / "app" / "streamlit_app.py")
APP_TIMEOUT_SECONDS = 60
SUBMIT_LABEL = "Tahmin et"
TAB_LABELS = [":material/person: Tek müşteri", ":material/format_list_numbered: Liste sırala", ":material/monitoring: Model performansı"]
TEMPLATE_LABEL = "Örnek CSV şablonunu indir"
CV_ROC_AUC = 0.8012
CV_PR_AUC = 0.4553
HIGH_EXAMPLE_LABEL = "Yüksek olasılıklı müşteri"
EXAMPLE_LIST_LABEL = "Örnek listeyle dene"
WEEK8_SUMMARY_PATH = PROJECT_ROOT / "reports" / "haftalik" / "hafta8_ozet.json"
LOGO_DIR = PROJECT_ROOT / "app" / "assets"
SVG_ROOT_TAG = "{http://www.w3.org/2000/svg}svg"
EXAMPLE_ROWS = [PREDICT_CUSTOMER, {**PREDICT_CUSTOMER, "poutcome": "failure"}, {**PREDICT_CUSTOMER, "age": 60, "poutcome": "failure"}, {**PREDICT_CUSTOMER, "age": 30}]


@pytest.fixture(autouse=True)
def clear_model_cache():
    # Arayüz modeli @st.cache_resource ile tutar, testler arasında farklı model kullanılabilmesi için temizlenir.
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


@pytest.fixture(scope="module")
def synthetic_bundle():
    return make_bundle()


@pytest.fixture
def calibrated_bundle(synthetic_bundle):
    return replace(synthetic_bundle, metadata={**synthetic_bundle.metadata, "calibrated": True})


@pytest.fixture
def example_customers(monkeypatch):
    # Ham veri yerine küçük bir müşteri tablosu, örnek düğmelerinin davranışı hızlıca sınanır.
    monkeypatch.setattr(demo_data, "load_test_customers", lambda: pd.DataFrame(EXAMPLE_ROWS))


def run_app() -> AppTest:
    return AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT_SECONDS).run()


def metric_values(app: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in app.metric}


def click(app: AppTest, label: str) -> AppTest:
    next(button for button in app.button if button.label == label).click()
    return app.run()


def batch_csv(rows: list[dict[str, int | str]]) -> bytes:
    header = CSV_SEP.join(rows[0])
    lines = [CSV_SEP.join(str(value) for value in row.values()) for row in rows]
    return "\n".join([header, *lines]).encode("utf-8")


def test_form_submission_shows_the_result_card(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()
    assert not app.exception
    assert [tab.label for tab in app.tabs] == TAB_LABELS

    app.selectbox(key="poutcome").select("success")
    next(button for button in app.button if button.label == SUBMIT_LABEL).click()
    app.run()

    assert not app.exception
    values = metric_values(app)
    assert values["Kabul olasılığı"].startswith("%")
    assert values["Karar"] == "Kabul eder"
    assert values["Olasılık bandı"] == "Yüksek"
    text = " ".join(item.value for item in app.markdown)
    assert "Önceki kampanyanın sonucu" in text


def test_month_options_are_listed_in_calendar_order(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)

    app = run_app()

    assert app.selectbox(key="month").options == [
        "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
    ]


def test_pdays_default_is_explained_by_a_visible_caption(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)

    app = run_app()

    assert app.number_input(key="pdays").value == -1
    assert "-1: müşteri daha önce hiçbir kampanyada aranmadı." in [caption.value for caption in app.caption]


def test_result_card_is_not_shown_before_the_form_is_submitted(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)

    app = run_app()

    assert "Kabul olasılığı" not in metric_values(app)


def test_sidebar_shows_threshold_and_base_rate_from_the_bundle(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)

    app = run_app()

    sidebar_metrics = {metric.label: metric.value for metric in app.sidebar.metric}
    assert sidebar_metrics["Karar eşiği"] == "%50,0"
    assert sidebar_metrics["Genel oran"] == "%12,0"
    # Sentetik pakette seçim özeti yok, CV metrikleri gösterilmez.
    assert "CV ROC-AUC" not in sidebar_metrics


def test_sidebar_shows_model_and_cv_metrics_when_the_bundle_has_a_selection_summary(monkeypatch, synthetic_bundle) -> None:
    summary = {"oof_summary": {"roc_auc": {"mean": CV_ROC_AUC}, "pr_auc": {"mean": CV_PR_AUC}}}
    bundle = replace(synthetic_bundle, metadata={**synthetic_bundle.metadata, "model": XGBOOST, "calibrated": True, "selected": summary})
    monkeypatch.setattr(model_store, "load_bundle", lambda: bundle)

    app = run_app()

    sidebar_metrics = {metric.label: metric.value for metric in app.sidebar.metric}
    assert "**Model:** XGBoost, olasılıklar kalibre edilmiş" in [item.value for item in app.sidebar.markdown]
    assert sidebar_metrics["CV ROC-AUC"] == "0,801"
    assert sidebar_metrics["CV PR-AUC"] == "0,455"


def test_batch_upload_shows_summary_metrics_and_the_ranked_table(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    rows = [PREDICT_CUSTOMER, {**PREDICT_CUSTOMER, "poutcome": "failure"}, {**PREDICT_CUSTOMER, "age": -5}]
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv(rows), "text/csv").run()

    assert not app.exception
    values = metric_values(app)
    assert values["Sıralanan müşteri"] == "2"
    assert values["Kabul edecek"] == "1"
    assert values["Geçersiz satır"] == "1"
    assert len(app.dataframe) >= 1


def test_batch_table_shows_turkish_category_names_and_no_error_text_for_valid_rows(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv([PREDICT_CUSTOMER]), "text/csv").run()

    table = app.dataframe[0].value
    assert table["Meslek"].tolist() == ["Teknisyen"]
    assert table["Olasılık bandı"].tolist() == ["Yüksek"]
    assert table["Hata"].tolist() == [""]


def test_batch_tab_offers_a_csv_template(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)

    app = run_app()

    labels = [button.proto.label for button in app.get("download_button")]
    assert TEMPLATE_LABEL in labels


def test_missing_model_shows_a_clear_message_without_a_traceback(monkeypatch, tmp_path) -> None:
    original = model_store.load_bundle
    monkeypatch.setattr(model_store, "load_bundle", lambda: original(tmp_path / "yok.joblib"))

    app = run_app()

    assert not app.exception
    assert [error.value for error in app.error] == ["Model bulunamadı. Önce `python notebooks/build_model_kaydi.py` çalıştırın."]
    assert len(app.button) == 0


def test_app_works_with_the_saved_real_model() -> None:
    if not MODEL_PATH.exists():
        pytest.skip(f"{MODEL_PATH} yok, gerçek model ile arayüz denemesi atlandı. python notebooks/build_model_kaydi.py ile üretilir.")
    app = run_app()

    next(button for button in app.button if button.label == SUBMIT_LABEL).click()
    app.run()

    assert not app.exception and "Kabul olasılığı" in metric_values(app)
    assert {metric.label for metric in app.sidebar.metric} >= {"Karar eşiği", "CV ROC-AUC", "CV PR-AUC"}


def test_example_button_fills_the_form_and_shows_its_result(monkeypatch, synthetic_bundle, example_customers) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()

    click(app, HIGH_EXAMPLE_LABEL)

    assert not app.exception
    assert app.selectbox(key="poutcome").value == "success"
    assert metric_values(app)["Olasılık bandı"] == "Yüksek"


def test_example_buttons_are_replaced_by_a_note_when_the_raw_data_is_missing(monkeypatch, synthetic_bundle) -> None:
    def missing_data() -> pd.DataFrame:
        raise FileNotFoundError("bank-full.csv")

    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    monkeypatch.setattr(demo_data, "load_test_customers", missing_data)

    app = run_app()

    assert not app.exception
    assert HIGH_EXAMPLE_LABEL not in [button.label for button in app.button]
    assert EXAMPLE_LIST_LABEL not in [button.label for button in app.button]
    assert any("data/raw/bank-full.csv" in caption.value for caption in app.caption)


def test_result_shows_the_factor_chart_and_two_what_if_comparisons(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()

    click(app, SUBMIT_LABEL)

    headings = " ".join(item.value for item in app.markdown)
    assert "Tüm değişkenlerin etkisi" in headings and "Ne olursa?" in headings
    assert len(app.tabs[0].get("vega_lite_chart")) == 3


def test_example_list_is_ranked_and_stays_after_the_planner_slider_moves(monkeypatch, calibrated_bundle, example_customers) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: calibrated_bundle)
    app = click(run_app(), EXAMPLE_LIST_LABEL)

    app.slider[0].set_value(3).run()

    assert not app.exception
    assert metric_values(app)["Sıralanan müşteri"] == str(len(EXAMPLE_ROWS))
    assert len(app.dataframe) >= 1


def test_planner_metrics_follow_the_selected_call_count(monkeypatch, calibrated_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: calibrated_bundle)
    app = run_app()
    app.get("file_uploader")[0].upload("liste.csv", batch_csv(EXAMPLE_ROWS), "text/csv").run()

    app.slider[0].set_value(3).run()

    plan = plan_calls(predict_batch(pd.DataFrame(EXAMPLE_ROWS), calibrated_bundle)["probability"], 3)
    values = metric_values(app)
    assert values["Beklenen kabul"] == format_number(plan.expected_acceptances, 1)
    assert values["Rastgele aramada beklenen"] == format_number(plan.random_expected_acceptances, 1)
    assert values["Rastgeleye göre"] == f"{format_number(plan.lift, 1)} kat"


def test_planner_is_not_shown_for_an_uncalibrated_model(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv(EXAMPLE_ROWS), "text/csv").run()

    assert len(app.slider) == 0 and "Beklenen kabul" not in metric_values(app)


@pytest.mark.parametrize("rows", [[PREDICT_CUSTOMER], [{**PREDICT_CUSTOMER, "age": -5}]])
def test_planner_needs_at_least_two_valid_rows(monkeypatch, calibrated_bundle, rows) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: calibrated_bundle)
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv(rows), "text/csv").run()

    assert not app.exception and len(app.slider) == 0


def test_performance_tab_shows_the_held_out_test_numbers_of_week8(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    summary = json.loads(WEEK8_SUMMARY_PATH.read_text(encoding="utf-8"))
    selected = summary["test_metrics"]["selected"]["metrics"]

    app = run_app()

    values = {metric.label: metric.value for metric in app.tabs[2].metric}
    assert values["Test ROC-AUC"] == format_number(selected["roc_auc"], 3)
    assert values["Test PR-AUC"] == format_number(selected["pr_auc"], 3)
    assert values["Duyarlılık (recall)"] == format_percent(selected["recall"], 1)
    assert values["Kesinlik (precision)"] == format_percent(selected["precision"], 1)
    thresholds = app.tabs[2].dataframe[0].value
    # Eşikler JSON'da 4 basamakla tutulur, tabloda 2 ondalıkla yazılır (%24,35 kenar çubuğunda %24,4 olarak görünür).
    assert thresholds["Değer"].tolist() == [format_percent(summary["test_metrics"][key]["threshold"], 2) for key in ["selected", "default_0_5", "target_recall"]]
    confusion = app.tabs[2].dataframe[1].value
    counts = summary["confusion"]
    assert confusion.values.tolist() == [
        ["Kabul etmedi", format_number(counts["tn"]), format_number(counts["fp"])],
        ["Kabul etti", format_number(counts["fn"]), format_number(counts["tp"])],
    ]
    gain = app.tabs[2].dataframe[2].value
    assert gain["Yakalanan kabul"].tolist() == [format_percent(row["capture_rate"], 1) for row in summary["gain_table"]]
    assert len(app.tabs[2].get("vega_lite_chart")) == 1


def test_invalid_rows_show_empty_band_and_decision_instead_of_none(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv([PREDICT_CUSTOMER, {**PREDICT_CUSTOMER, "age": -5}]), "text/csv").run()

    invalid_row = app.dataframe[0].value.iloc[-1]
    assert (invalid_row["Olasılık bandı"], invalid_row["Karar"]) == ("", "")


def test_result_with_only_negligible_factors_shows_a_note_instead_of_a_chart(monkeypatch, synthetic_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: synthetic_bundle)
    negligible = [Factor("age", DIRECTION_INCREASES, 1e-5)]
    real_predict = predict_service.predict_customer
    monkeypatch.setattr(
        predict_service, "predict_customer",
        lambda customer, bundle: replace(real_predict(customer, bundle), top_factors=negligible, factors=negligible),
    )
    app = run_app()

    click(app, SUBMIT_LABEL)

    assert not app.exception
    assert "Tüm değişkenlerin etkisi" not in " ".join(item.value for item in app.markdown)
    assert len(app.tabs[0].get("vega_lite_chart")) == 2


def test_planner_is_not_shown_when_every_probability_is_zero(monkeypatch, calibrated_bundle) -> None:
    monkeypatch.setattr(model_store, "load_bundle", lambda: calibrated_bundle)
    real_batch = predict_service.predict_batch
    monkeypatch.setattr(predict_service, "predict_batch", lambda frame, bundle: real_batch(frame, bundle).assign(probability=0.0))
    app = run_app()

    app.get("file_uploader")[0].upload("liste.csv", batch_csv(EXAMPLE_ROWS), "text/csv").run()

    assert not app.exception and len(app.slider) == 0


def test_sidebar_shows_the_banktech_logo_even_without_a_model(monkeypatch, tmp_path) -> None:
    calls = []
    monkeypatch.setattr(st, "logo", lambda image, **options: calls.append((image, options)))
    original = model_store.load_bundle
    monkeypatch.setattr(model_store, "load_bundle", lambda: original(tmp_path / "yok.joblib"))

    app = run_app()

    assert not app.exception
    assert calls == [(str(LOGO_DIR / "banktech_logo.svg"), {"size": "large", "icon_image": str(LOGO_DIR / "banktech_icon.svg")})]


@pytest.mark.parametrize("file_name", ["banktech_logo.svg", "banktech_icon.svg"])
def test_logo_files_are_valid_svg_named_banktech(file_name) -> None:
    root = ElementTree.parse(LOGO_DIR / file_name).getroot()

    assert root.tag == SVG_ROOT_TAG and root.get("aria-label") == "BankTech"
