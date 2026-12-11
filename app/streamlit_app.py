"""Streamlit arayüzü: tek müşteri için kabul olasılığı, toplu CSV için sıralı liste ve kampanya planı, test sonuçları.

İnce katmandır: tahmin ve doğrulama src/predict_service.py ile src/schemas.py, planlama src/campaign.py, örnek müşteriler
src/demo_data.py, grafik tanımları src/charts.py içindedir. Burada yalnızca form, gösterim ve Türkçe etiketler vardır.
Çalıştırma: streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import json
from typing import Any

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from src import demo_data, model_store
from src.campaign import expected_acceptance_curve, plan_calls
from src.charts import campaign_chart, factor_chart, importance_chart, visible_factors, what_if_chart
from src.config import CATEGORY_VALUES, CSV_SEP, FEATURE_COLUMNS, MONTH_ORDER, NUMERIC_RANGES, PROJECT_ROOT, TARGET_RECALL
from src.formatting import format_number, format_percent
from src.model_store import ModelBundle
from src.modeling import LOGISTIC_REGRESSION, RANDOM_FOREST, XGBOOST
from src.predict_service import BAND_HIGH, BAND_LOW, BAND_MEDIUM, PredictionResult, predict_batch, predict_customer, what_if
from src.schemas import format_validation_errors

MODEL_MISSING_MESSAGE = "Model bulunamadı. Önce `python notebooks/build_model_kaydi.py` çalıştırın."
LOGO_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = LOGO_DIR / "banktech_logo.svg"
# Kenar çubuğu kapatıldığında sol üstte yalnızca ikon görünür.
LOGO_ICON_PATH = LOGO_DIR / "banktech_icon.svg"
PERCENT_POINT = 100
METRIC_DECIMALS = 3
BAND_LABELS = {BAND_HIGH: "Yüksek", BAND_MEDIUM: "Orta", BAND_LOW: "Düşük"}
BAND_HELP = {
    BAND_HIGH: "Kabul olasılığı karar eşiğinin üzerinde.",
    BAND_MEDIUM: "Kabul olasılığı genel kabul oranının üzerinde ama karar eşiğinin altında.",
    BAND_LOW: "Kabul olasılığı genel kabul oranının altında.",
}
# Renkler .streamlit/config.toml temasıyla aynı paletten gelir. Bant rengi her zaman metinle birlikte gösterilir.
BAND_COLORS = {BAND_HIGH: "#059669", BAND_MEDIUM: "#D97706", BAND_LOW: "#64748B"}
BAND_TEXT_COLORS = {BAND_HIGH: "green", BAND_MEDIUM: "orange", BAND_LOW: "gray"}
TRACK_COLOR = "#E4E7EB"
MARKER_COLOR = "#1E3A5F"
SCALE_TEXT_COLOR = "#64748B"
# Olasılık çubuğunun piksel ölçüleri
GAUGE_BAR_THICKNESS = 14
GAUGE_LABEL_ROW = 18
MODEL_LABELS = {XGBOOST: "XGBoost", RANDOM_FOREST: "Rastgele Orman", LOGISTIC_REGRESSION: "Lojistik Regresyon"}
FEATURE_LABELS = {
    "age": "Yaş", "job": "Meslek", "marital": "Medeni durum", "education": "Eğitim", "default": "Kredi temerrüdü",
    "balance": "Yıllık ortalama bakiye (euro)", "housing": "Konut kredisi", "loan": "Bireysel kredi", "contact": "İletişim türü",
    "day": "Ayın günü", "month": "Ay", "campaign": "Bu kampanyadaki arama sayısı", "pdays": "Önceki kampanyadan bu yana geçen gün",
    "previous": "Önceki kampanyalardaki arama sayısı", "poutcome": "Önceki kampanyanın sonucu",
}
VALUE_LABELS = {
    "job": {
        "admin.": "İdari personel", "blue-collar": "Mavi yaka", "entrepreneur": "Girişimci", "housemaid": "Ev hizmetleri",
        "management": "Yönetici", "retired": "Emekli", "self-employed": "Serbest meslek", "services": "Hizmet sektörü",
        "student": "Öğrenci", "technician": "Teknisyen", "unemployed": "İşsiz", "unknown": "Bilinmiyor",
    },
    "marital": {"divorced": "Boşanmış", "married": "Evli", "single": "Bekâr"},
    "education": {"primary": "İlköğretim", "secondary": "Ortaöğretim", "tertiary": "Yükseköğretim", "unknown": "Bilinmiyor"},
    "default": {"no": "Hayır", "yes": "Evet"},
    "housing": {"no": "Hayır", "yes": "Evet"},
    "loan": {"no": "Hayır", "yes": "Evet"},
    "contact": {"cellular": "Cep telefonu", "telephone": "Sabit telefon", "unknown": "Bilinmiyor"},
    "month": {
        "jan": "Ocak", "feb": "Şubat", "mar": "Mart", "apr": "Nisan", "may": "Mayıs", "jun": "Haziran",
        "jul": "Temmuz", "aug": "Ağustos", "sep": "Eylül", "oct": "Ekim", "nov": "Kasım", "dec": "Aralık",
    },
    "poutcome": {"failure": "Başarısız", "other": "Diğer", "success": "Başarılı", "unknown": "Bilinmiyor"},
}
NUMERIC_DEFAULTS = {"age": 40, "balance": 500, "day": 15, "campaign": 1, "pdays": -1, "previous": 0}
NUMERIC_HELP = {"balance": "Negatif değer, hesabın ekside olduğunu gösterir."}
# Alanın altında her zaman görünen açıklamalar (veri setinin özel kodlaması olan değerler)
NUMERIC_CAPTIONS = {"pdays": "-1: müşteri daha önce hiçbir kampanyada aranmadı."}
CATEGORY_DEFAULTS = {"job": "management", "marital": "married", "education": "secondary", "default": "no", "housing": "yes", "loan": "no", "contact": "cellular", "month": "may", "poutcome": "unknown"}
# Sonuç tablosunda gösterilen sütunlar ve başlıkları
BATCH_COLUMNS = {"probability": "Kabul olasılığı", "band": "Olasılık bandı", "will_accept": "Karar", "error": "Hata"}
DECISION_LABELS = {True: "Kabul eder", False: "Kabul etmez"}
TEMPLATE_FILE_NAME = "ornek_musteri_listesi.csv"
CSV_ENCODING = "utf-8-sig"
RAW_DATA_MISSING_MESSAGE = "Hazır örnekler için ham veri gerekli: `python src/download_data.py` ile data/raw/bank-full.csv indirilir."
EXAMPLE_LABELS = {BAND_HIGH: "Yüksek olasılıklı müşteri", BAND_MEDIUM: "Orta olasılıklı müşteri", BAND_LOW: "Düşük olasılıklı müşteri"}
# Sonucun form gönderilmeden de gösterilmesi (örnek düğmesine basıldığında) ve örnek listenin yeniden çalıştırmalarda korunması için
EXAMPLE_PENDING_KEY = "example_pending"
EXAMPLE_LIST_KEY = "example_list"
# "Ne olursa?" karşılaştırması. Ay alınmaz: verideki dönem etkisi (Hafta 8 zaman bazlı test) ayın etkisini kampanyanın etkisiyle karıştırır.
WHAT_IF_COLUMNS = {"contact": CATEGORY_VALUES["contact"], "campaign": [1, 2, 3, 4, 5]}
MIN_PLANNER_ROWS = 2
DEFAULT_CALL_SHARE = 0.2
PERFORMANCE_SUMMARY_PATH = PROJECT_ROOT / "reports" / "haftalik" / "hafta8_ozet.json"
THRESHOLD_LABELS = {"selected": "Seçilen eşik (en yüksek F1)", "default_0_5": "Varsayılan eşik", "target_recall": f"Hedef duyarlılık ({format_percent(TARGET_RECALL, 0)})"}


@st.cache_resource(show_spinner="Model yükleniyor...")
def get_bundle() -> ModelBundle:
    return model_store.load_bundle()


def load_bundle_or_stop() -> ModelBundle:
    try:
        return get_bundle()
    except FileNotFoundError:
        st.error(MODEL_MISSING_MESSAGE)
        st.stop()


@st.cache_resource(show_spinner="Örnek müşteriler hazırlanıyor...")
def get_test_customers() -> pd.DataFrame:
    return demo_data.load_test_customers()


@st.cache_resource(show_spinner="Örnek müşteriler hazırlanıyor...")
def get_examples(_bundle: ModelBundle) -> dict[str, dict[str, object]]:
    return demo_data.example_customers(get_test_customers(), _bundle)


def raw_data_available() -> bool:
    try:
        get_test_customers()
    except FileNotFoundError:
        return False
    return True


def seed_form_defaults() -> None:
    """Form alanlarının başlangıç değerleri oturum durumuna bir kez yazılır.

    Alanlara ayrıca value/index verilmez, böylece örnek düğmesi alanları oturum durumu üzerinden uyarısız doldurabilir.
    """
    for column, value in {**NUMERIC_DEFAULTS, **CATEGORY_DEFAULTS}.items():
        st.session_state.setdefault(column, value)


def category_input(column: str) -> str:
    options = MONTH_ORDER if column == "month" else CATEGORY_VALUES[column]
    return st.selectbox(FEATURE_LABELS[column], options, format_func=VALUE_LABELS[column].get, key=column)


def number_field(column: str) -> int:
    minimum, maximum = NUMERIC_RANGES[column]
    value = int(st.number_input(FEATURE_LABELS[column], min_value=minimum, max_value=maximum, step=1, help=NUMERIC_HELP.get(column), key=column))
    if column in NUMERIC_CAPTIONS:
        st.caption(NUMERIC_CAPTIONS[column])
    return value


def model_sidebar(bundle: ModelBundle) -> None:
    """Modelin karar eşiği, genel kabul oranı ve (pakette varsa) seçim özetindeki CV metrikleri. Sayılar model paketinden okunur."""
    with st.sidebar:
        st.subheader(":material/model_training: Model hakkında")
        model_name = bundle.metadata.get("model")
        if model_name is not None:
            suffix = ", olasılıklar kalibre edilmiş" if bundle.metadata.get("calibrated") else ""
            st.markdown(f"**Model:** {MODEL_LABELS.get(model_name, model_name)}{suffix}")
        threshold_column, base_rate_column = st.columns(2)
        threshold_column.metric("Karar eşiği", format_percent(bundle.threshold, 1), help="Bu olasılığın üzerindeki müşteriler için karar \"Kabul eder\" olur.")
        base_rate_column.metric("Genel oran", format_percent(bundle.base_rate, 1), help="Genel kabul oranı: eğitim verisinde kampanyayı kabul eden müşterilerin oranı.")
        oof_summary = bundle.metadata.get("selected", {}).get("oof_summary")
        if oof_summary is not None:
            roc_column, pr_column = st.columns(2)
            roc_column.metric("CV ROC-AUC", format_number(oof_summary["roc_auc"]["mean"], METRIC_DECIMALS))
            pr_column.metric("CV PR-AUC", format_number(oof_summary["pr_auc"]["mean"], METRIC_DECIMALS))
        st.divider()
        st.markdown("**Olasılık bantları**")
        for band, label in BAND_LABELS.items():
            st.markdown(f":{BAND_TEXT_COLORS[band]}-badge[{label}] {BAND_HELP[band]}")
        st.caption("Görüşme süresi (duration) görüşme bitmeden bilinemediği için modelde kullanılmaz.")


def fill_with_example(customer: dict[str, object]) -> None:
    st.session_state.update(customer)
    st.session_state[EXAMPLE_PENDING_KEY] = True


def example_buttons(bundle: ModelBundle) -> None:
    """Test kısmındaki gerçek müşterilerden her olasılık bandı için bir örnek, formu doldurur ve sonucu gösterir."""
    if not raw_data_available():
        st.caption(RAW_DATA_MISSING_MESSAGE)
        return
    examples = get_examples(bundle)
    with st.container(horizontal=True):
        for band, customer in examples.items():
            st.button(EXAMPLE_LABELS[band], on_click=fill_with_example, args=(customer,), icon=":material/person_search:")
    st.caption("Örnekler, modelin eğitimde görmediği test kısmındaki gerçek müşterilerdir. Olasılıkları her seferinde modelle hesaplanır.")


def customer_form() -> dict[str, int | str] | None:
    """Formu çizer. Gönderildiyse ya da örnek düğmesiyle doldurulduysa müşteri bilgilerini, aksi halde None döndürür."""
    with st.form("customer_form", border=False):
        personal, financial, campaign = st.columns(3)
        with personal.container(border=True):
            st.markdown("##### :material/person: Müşteri")
            values = {"age": number_field("age"), "job": category_input("job"), "marital": category_input("marital"), "education": category_input("education")}
        with financial.container(border=True):
            st.markdown("##### :material/account_balance_wallet: Finansal durum")
            values |= {"balance": number_field("balance"), "default": category_input("default"), "housing": category_input("housing"), "loan": category_input("loan")}
        with campaign.container(border=True):
            st.markdown("##### :material/campaign: Kampanya")
            values |= {
                "contact": category_input("contact"), "day": number_field("day"), "month": category_input("month"), "campaign": number_field("campaign"),
                "pdays": number_field("pdays"), "previous": number_field("previous"), "poutcome": category_input("poutcome"),
            }
        submitted = st.form_submit_button("Tahmin et", type="primary", icon=":material/insights:")
    filled_by_example = st.session_state.pop(EXAMPLE_PENDING_KEY, False)
    return {column: values[column] for column in FEATURE_COLUMNS} if submitted or filled_by_example else None


def probability_gauge(result: PredictionResult, bundle: ModelBundle) -> str:
    """0-%100 çubuğunda müşterinin olasılığı, genel kabul oranı ve karar eşiği işaretleriyle (HTML).

    Etiketler çizginin sağına ve iki ayrı yüksekliğe yazılır, böylece birbirine binmez. Eşik ve genel oran çubuğun sol yarısında olduğu
    sürece dar ekranda da taşmaz. İşaret çizgileri yalnızca çubuğun boyunca iner, ölçek yazılarının üstünden geçmez. İçeriğe yalnızca koddaki sayılar girer.
    """
    def marker(position: float, label: str, rise: int) -> str:
        return (
            f'<div style="position:absolute;left:{position * PERCENT_POINT:.2f}%;top:-{rise}px;bottom:-4px;border-left:2px dashed {MARKER_COLOR}">'
            f'<span style="position:absolute;top:-2px;left:6px;font-size:12px;line-height:14px;white-space:nowrap;color:{MARKER_COLOR}">{label}</span></div>'
        )

    track = (
        f'<div style="height:{GAUGE_BAR_THICKNESS}px;background:{TRACK_COLOR};border-radius:999px;overflow:hidden">'
        f'<div style="width:{result.probability * PERCENT_POINT:.2f}%;height:100%;background:{BAND_COLORS[result.band]};border-radius:999px"></div></div>'
    )
    scale = f'<div style="display:flex;justify-content:space-between;font-size:12px;color:{SCALE_TEXT_COLOR};margin-top:6px"><span>%0</span><span>%50</span><span>%100</span></div>'
    markers = (
        marker(bundle.base_rate, f"Genel oran {format_percent(bundle.base_rate, 1)}", 2 * GAUGE_LABEL_ROW)
        + marker(bundle.threshold, f"Eşik {format_percent(bundle.threshold, 1)}", GAUGE_LABEL_ROW)
    )
    bar = f'<div style="position:relative">{track}{markers}</div>'
    return f'<div role="img" aria-label="Kabul olasılığı {format_percent(result.probability, 1)}" style="margin:{2 * GAUGE_LABEL_ROW + 4}px 0 4px">{bar}{scale}</div>'


def show_factors(result: PredictionResult) -> None:
    st.markdown("##### Kararı en çok etkileyen 3 etken")
    top_factors = visible_factors(result.top_factors)
    if not top_factors:
        st.write("Bu müşteri tüm değişkenlerde referans değerlere yakın, belirgin bir etken yok.")
        return
    for factor in top_factors:
        effect = f"{format_number(abs(factor.effect) * PERCENT_POINT, 1)} puan"
        # Grafikteki mavi-kırmızı ayrımıyla aynı renkler kullanılır.
        color, icon = ("blue", "trending_up") if factor.effect > 0 else ("red", "trending_down")
        st.markdown(f":{color}[:material/{icon}:] **{FEATURE_LABELS[factor.feature]}** olasılığı **{effect} {factor.direction}**")
    st.caption("Etkenler, ilgili bilgi eğitim verisindeki tipik değerle değiştirildiğinde olasılığın ne kadar değiştiğine bakılarak bulunur.")
    st.markdown("##### Tüm değişkenlerin etkisi")
    st.vega_lite_chart(factor_chart(result.factors, FEATURE_LABELS), width="stretch")


def show_what_if(customer: dict[str, int | str], bundle: ModelBundle) -> None:
    """Müşterinin yalnızca bir bilgisi değişseydi olasılığın ne olacağı: iletişim türü ve bu kampanyadaki arama sayısı."""
    st.markdown("##### Ne olursa?")
    st.caption(
        "Diğer bilgiler aynı kalırken yalnızca bir bilgi değiştirildiğinde modelin verdiği kabul olasılığı. Model verideki ilişkileri "
        "öğrenir, bu karşılaştırma neden-sonuç ilişkisi göstermez. Ay, verideki dönem etkisi nedeniyle karşılaştırmaya alınmadı."
    )
    for (column, values), chart_column in zip(WHAT_IF_COLUMNS.items(), st.columns(len(WHAT_IF_COLUMNS))):
        # Arama sayısı 5'ten büyükse müşterinin kendi değeri de karşılaştırmaya eklenir.
        if customer[column] not in values:
            values = sorted([*values, customer[column]])
        with chart_column:
            st.markdown(f"**{FEATURE_LABELS[column]}** değişirse")
            comparison = what_if(customer, bundle, column, values)
            st.vega_lite_chart(what_if_chart(comparison, customer[column], VALUE_LABELS.get(column, {}), bundle.threshold), width="stretch")


def show_result(customer: dict[str, int | str], bundle: ModelBundle) -> None:
    try:
        result = predict_customer(customer, bundle)
    except ValidationError as error:
        st.error("Girilen bilgilerde sorun var:", icon=":material/error:")
        for message in format_validation_errors(error):
            st.markdown(f"- {message}")
        return
    with st.container(border=True):
        st.markdown("#### :material/analytics: Tahmin sonucu")
        probability_column, decision_column, band_column = st.columns(3)
        probability_column.metric("Kabul olasılığı", format_percent(result.probability, 1))
        decision_column.metric("Karar", DECISION_LABELS[result.will_accept])
        band_column.metric("Olasılık bandı", BAND_LABELS[result.band], help=BAND_HELP[result.band])
        st.html(probability_gauge(result, bundle))
        st.caption(BAND_HELP[result.band])
        st.divider()
        show_factors(result)
        st.divider()
        show_what_if(customer, bundle)


def tab_single_customer(bundle: ModelBundle) -> None:
    example_buttons(bundle)
    customer = customer_form()
    if customer is not None:
        show_result(customer, bundle)


def template_csv() -> bytes:
    """Formdaki varsayılan değerlerle tek satırlık, doğrudan yüklenebilir örnek dosya."""
    row = {column: {**NUMERIC_DEFAULTS, **CATEGORY_DEFAULTS}[column] for column in FEATURE_COLUMNS}
    return pd.DataFrame([row]).to_csv(sep=CSV_SEP, index=False).encode(CSV_ENCODING)


def read_uploaded_csv(uploaded: st.runtime.uploaded_file_manager.UploadedFile) -> pd.DataFrame | None:
    try:
        return pd.read_csv(uploaded, sep=CSV_SEP)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        st.error(f"Dosya okunamadı. CSV dosyası `{CSV_SEP}` ile ayrılmış ve bank-full.csv sütun düzeninde olmalı.")
        return None


def use_example_list() -> None:
    st.session_state[EXAMPLE_LIST_KEY] = True


def batch_upload_section() -> st.runtime.uploaded_file_manager.UploadedFile | None:
    upload_column, help_column = st.columns([3, 2])
    with upload_column:
        uploaded = st.file_uploader("Müşteri listesi (CSV)", type="csv")
        if raw_data_available():
            st.button("Örnek listeyle dene", on_click=use_example_list, icon=":material/playlist_add_check:")
    with help_column.container(border=True):
        st.markdown("##### :material/description: Dosya biçimi")
        st.markdown(f"Ayırıcı `{CSV_SEP}`, sütunlar bank-full.csv düzeninde. `duration` ve `y` sütunları varsa yok sayılır.")
        st.download_button("Örnek CSV şablonunu indir", template_csv(), file_name=TEMPLATE_FILE_NAME, mime="text/csv", icon=":material/download:")
    return uploaded


def batch_frame(uploaded: st.runtime.uploaded_file_manager.UploadedFile | None) -> pd.DataFrame | None:
    """Yüklenen dosya varsa o, yoksa (düğmeyle seçildiyse) test kısmından örnek liste. Seçim oturum durumunda tutulur."""
    if uploaded is not None:
        return read_uploaded_csv(uploaded)
    if not st.session_state.get(EXAMPLE_LIST_KEY):
        return None
    example_list = demo_data.example_customer_list(get_test_customers())
    st.info(f"Test kısmından seçilen {format_number(len(example_list))} gerçek müşteri sıralanıyor. Kendi listenizi yükleyerek değiştirebilirsiniz.", icon=":material/info:")
    return example_list


def campaign_planner(probabilities: pd.Series, bundle: ModelBundle) -> None:
    """Olasılığa göre sıralı listede ilk N müşteri aranırsa beklenen kabul sayısı, rastgele aramayla karşılaştırmalı."""
    # Bütün olasılıklar 0 ise beklenen kabul yoktur ve rastgeleye göre oran tanımsızdır.
    if not bundle.metadata.get("calibrated") or len(probabilities) < MIN_PLANNER_ROWS or probabilities.sum() == 0:
        return
    with st.container(border=True):
        st.markdown("#### :material/call: Kampanya planı")
        default_count = max(1, round(len(probabilities) * DEFAULT_CALL_SHARE))
        call_count = st.slider("Aranacak müşteri sayısı (olasılığı en yüksek olanlardan başlayarak)", 1, len(probabilities), default_count)
        plan = plan_calls(probabilities, call_count)
        expected_column, random_column, lift_column = st.columns(3)
        expected_column.metric("Beklenen kabul", format_number(plan.expected_acceptances, 1), help="Aranan müşterilerin kabul olasılıkları toplamı.")
        random_column.metric("Rastgele aramada beklenen", format_number(plan.random_expected_acceptances, 1), help="Aynı listeden aynı sayıda müşteri rastgele aransaydı: sayı × listedeki ortalama olasılık.")
        lift_column.metric("Rastgeleye göre", f"{format_number(plan.lift, 1)} kat")
        st.vega_lite_chart(campaign_chart(expected_acceptance_curve(probabilities), call_count), width="stretch")
        st.caption(
            "Model olasılıkları kalibre edildiği için bir grubun olasılıkları toplamı, o grupta beklenen kabul sayısıdır. Gerçek sonuç bu "
            "değerin çevresinde değişir. Bütün liste arandığında iki çizgi aynı noktada birleşir."
        )


def tab_batch(bundle: ModelBundle) -> None:
    frame = batch_frame(batch_upload_section())
    if frame is None:
        return
    missing = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    if missing:
        st.error(f"Dosyada şu sütunlar eksik: {', '.join(missing)}.")
        return
    with st.spinner("Tahminler hesaplanıyor..."):
        result = predict_batch(frame, bundle)
    invalid = result["error"].notna()
    ranked_column, accepting_column, invalid_column = st.columns(3)
    ranked_column.metric("Sıralanan müşteri", format_number(int((~invalid).sum())), border=True)
    accepting_column.metric("Kabul edecek", format_number(int(result.loc[~invalid, "will_accept"].astype(bool).sum())), border=True)
    invalid_column.metric("Geçersiz satır", format_number(int(invalid.sum())), border=True)
    campaign_planner(result.loc[~invalid, "probability"], bundle)
    shown = result.assign(will_accept=result["will_accept"].map(DECISION_LABELS), error=result["error"].fillna(""))[[*BATCH_COLUMNS, *FEATURE_COLUMNS]]
    # Ekranda bant ve kategoriler Türkçe görünen adlarıyla gösterilir, indirilen dosya ham değerleri korur.
    display_labels = {"band": BAND_LABELS, **VALUE_LABELS}
    translated = shown.assign(**{column: shown[column].map(labels).fillna(shown[column]) for column, labels in display_labels.items()})
    # Geçersiz satırların bandı ve kararı yoktur, ekranda "None" yerine boş görünür.
    translated[["band", "will_accept"]] = translated[["band", "will_accept"]].fillna("")
    st.dataframe(
        translated.rename(columns={**BATCH_COLUMNS, **FEATURE_LABELS}),
        column_config={"Kabul olasılığı": st.column_config.ProgressColumn("Kabul olasılığı", min_value=0.0, max_value=1.0, format="percent")},
        hide_index=False,
    )
    if invalid.any():
        with st.expander("Geçersiz satırların nedenleri", icon=":material/warning:"):
            st.dataframe(result.loc[invalid, ["error"]].rename(columns={"error": "Neden"}))
    st.download_button(
        "Sonucu CSV olarak indir", shown.to_csv(sep=CSV_SEP, index=False).encode(CSV_ENCODING), file_name="tahmin_sonuclari.csv",
        mime="text/csv", type="primary", icon=":material/download:",
    )


def load_performance_summary() -> dict[str, Any]:
    return json.loads(PERFORMANCE_SUMMARY_PATH.read_text(encoding="utf-8"))


def threshold_table(test_metrics: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for key, label in THRESHOLD_LABELS.items():
        entry = test_metrics[key]
        metrics = entry["metrics"]
        rows.append({
            "Eşik": label,
            "Değer": format_percent(entry["threshold"], 2),
            "Kesinlik": format_percent(metrics["precision"], 1),
            "Duyarlılık": format_percent(metrics["recall"], 1),
            "F1": format_number(metrics["f1"], 3),
            "Doğruluk": format_percent(metrics["accuracy"], 1),
            "Aranacak pay": format_percent(entry["predicted_positive_share"], 1),
        })
    return pd.DataFrame(rows)


def confusion_table(confusion: dict[str, int]) -> pd.DataFrame:
    # Satır adları ayrı sütunda tutulur: indeks sütunu dar olduğu için uzun adlar kesiliyordu.
    return pd.DataFrame({
        "Gerçek": ["Kabul etmedi", "Kabul etti"],
        "Tahmin: kabul etmez": [format_number(confusion["tn"]), format_number(confusion["fn"])],
        "Tahmin: kabul eder": [format_number(confusion["fp"]), format_number(confusion["tp"])],
    })


def gain_table(rows: list[dict[str, float]]) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "Aranan pay": format_percent(row["fraction"], 0), "Aranan müşteri": format_number(row["contacted"]),
            "Yakalanan kabul sayısı": format_number(row["captured_positives"]), "Yakalanan kabul": format_percent(row["capture_rate"], 1),
            "Rastgeleye göre": f"{format_number(row['lift'], 2)} kat",
        }
        for row in rows
    ])


def tab_performance() -> None:
    """Hafta 8'de test kısmında bir kez hesaplanan sonuçlar (reports/haftalik/hafta8_ozet.json). Sayılar dosyadan okunur."""
    summary = load_performance_summary()
    split, selected = summary["split"], summary["test_metrics"]["selected"]
    st.markdown(
        f"Sonuçlar, modelin eğitimde hiç görmediği **{format_number(split['test_rows'])} müşterilik test kısmında** bir kez hesaplandı. "
        f"Bu müşterilerde kabul oranı {format_percent(split['test_positive_rate'], 1)}."
    )
    roc_column, pr_column, recall_column, precision_column = st.columns(4)
    roc_column.metric("Test ROC-AUC", format_number(selected["metrics"]["roc_auc"], 3), border=True)
    pr_column.metric("Test PR-AUC", format_number(selected["metrics"]["pr_auc"], 3), border=True, help=f"Rastgele sıralamada PR-AUC genel kabul oranına ({format_number(split['test_positive_rate'], 3)}) eşittir.")
    recall_column.metric("Duyarlılık (recall)", format_percent(selected["metrics"]["recall"], 1), border=True, help="Kabul eden müşterilerin ne kadarının bulunduğu (seçilen eşikte).")
    precision_column.metric("Kesinlik (precision)", format_percent(selected["metrics"]["precision"], 1), border=True, help="\"Kabul eder\" denen müşterilerin ne kadarının gerçekten kabul ettiği (seçilen eşikte).")
    st.markdown("##### Eşiğe göre sonuçlar")
    st.dataframe(threshold_table(summary["test_metrics"]), hide_index=True)
    st.markdown("##### Karışıklık matrisi (seçilen eşik)")
    confusion, (matrix_column, reading_column) = selected["confusion"], st.columns(2)
    matrix_column.dataframe(confusion_table(confusion), hide_index=True)
    reading_column.markdown(
        f"Seçilen eşikte {format_number(confusion['tp'] + confusion['fp'])} müşteri için \"kabul eder\" denir, bunların "
        f"{format_number(confusion['tp'])} tanesi gerçekten kabul etti. Kabul eden {format_number(confusion['tp'] + confusion['fn'])} "
        f"müşterinin {format_number(confusion['fn'])} tanesi kaçırıldı."
    )
    st.markdown("##### Listenin başını aramak ne kazandırır?")
    st.dataframe(gain_table(summary["gain_table"]), hide_index=True)
    st.caption("Müşteriler olasılığa göre sıralanıp listenin başından aranırsa, kabul eden müşterilerin ne kadarının bulunduğu.")
    st.markdown("##### Değişkenlerin önemi")
    st.vega_lite_chart(importance_chart(summary["permutation_importance"], FEATURE_LABELS), width="stretch")
    time_based = summary["time_based"]
    unknown_contact = next(group for group in summary["group_metrics"]["contact"] if group["group"] == "unknown")
    st.warning(
        f"**Sınırlılıklar.** Veri zaman sırasına göre bölündüğünde ROC-AUC {format_number(time_based['roc_auc'], 3)}, PR-AUC "
        f"{format_number(time_based['pr_auc'], 3)} oldu. Eğitim döneminde kabul oranı {format_percent(time_based['train_positive_rate'], 1)}, "
        f"test döneminde {format_percent(time_based['test_positive_rate'], 1)}, yani model yeni dönemlere aynı başarıyla taşınamayabilir. "
        f"İletişim türü bilinmeyen müşterilerde PR-AUC {format_number(unknown_contact['pr_auc'], 3)} (bu grupta kabul oranı "
        f"{format_percent(unknown_contact['positive_rate'], 1)}).",
        icon=":material/warning:",
    )


def main() -> None:
    st.set_page_config(page_title="Müşteri Yanıt Tahmini", page_icon=":material/account_balance:", layout="wide")
    st.logo(str(LOGO_PATH), size="large", icon_image=str(LOGO_ICON_PATH))
    st.caption("BANKTECH · BANKA PAZARLAMA KAMPANYASI")
    st.title("Müşteri Yanıt Tahmini")
    st.markdown("Müşterinin kampanya teklifini kabul etme olasılığını tahmin eder. Tek bir müşteriyi değerlendirin ya da bir listeyi olasılığa göre sıralayın.")
    bundle = load_bundle_or_stop()
    seed_form_defaults()
    model_sidebar(bundle)
    single_tab, batch_tab, performance_tab = st.tabs([":material/person: Tek müşteri", ":material/format_list_numbered: Liste sırala", ":material/monitoring: Model performansı"])
    with single_tab:
        tab_single_customer(bundle)
    with batch_tab:
        tab_batch(bundle)
    with performance_tab:
        tab_performance()


main()
