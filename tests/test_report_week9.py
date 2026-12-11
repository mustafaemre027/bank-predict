import copy
import json

import pytest
from docx import Document

from reports.hafta9_rapor import (
    EARLIER_FIGURES,
    EVALUATION_FIGURES,
    FIGURES_DIR,
    INTERFACE_FIGURES,
    SECURITY_PATH,
    SHOWN_INVALID_EXAMPLES,
    USABILITY_PATH,
    band_rule_text,
    build_report,
    check_summary,
    describe_acceptance,
    describe_security,
    describe_timing,
    describe_usability,
    load_summaries,
)
from src.acceptance import ACCEPTANCE_CRITERIA
from src.formatting import format_number
from tests.test_report_docx import command_references, document_text

CAPTAIN_ID = "230260054"
WEEK9_HEADINGS = [
    "9. HAFTA İLERLEME RAPORU",
    "ÖZET",
    "1. GİRİŞ",
    "2. YÖNTEM",
    "2.1. İlgili Çalışmalar",
    "3.4. Proje Sonrası",
    "4.1. Veri Anlama",
    "4.2. Veri Hazırlama",
    "4.3. Modelleme",
    "4.4. Değerlendirme",
    "4.4.1. Final Modelin Test Sonuçları",
    "4.4.2. Karmaşıklık Matrisi ve Kazanç Tablosu",
    "4.4.3. Zamana Göre Ayrılmış Test",
    "4.4.4. Değişken Önemleri",
    "4.5. Model Kaydı ve Tahmin Servisi",
    "4.6. Arayüz",
    "4.6.4. Kullanılabilirlik Denemesi",
    "4.7. Testler ve Güvenlik İncelemesi",
    "4.8. Projenin Genel Değerlendirmesi",
    "4.8.1. Sonuçlar",
    "4.8.2. Sınırlılıklar",
    "4.8.3. Öneriler",
    "4.8.4. Kabul Kriterleri",
    "KAYNAKLAR",
]
# Rapor kısa tutulur: şekil sayısı ve metin uzunluğu bu sınırları aşmamalı.
MAX_FIGURES = 9
MAX_WORDS = 3600
PLACEHOLDER_MARKS = ["[TASLAK]", "yazılacak", "eklenecek", "doldurulacak"]
# Projede yapılmamış iş kalmadı, raporda gelecek zamanlı iş cümlesi olmamalı.
PENDING_WORK_PHRASES = ["yapılacak", "edilecek", "sınanacak", "kaydedilecek", "istenecek", "denenecek", "verilecek"]
FORBIDDEN_PHRASES = ["Oysa", "belirgin şekilde", "ortaya konmuş", "dikkat çekici", "anlamına gelmez", "kadarı", ";"]
# Final raporu bu rapordur, ayrı bir belgeye gönderme yapılmamalı.
SEPARATE_REPORT_PHRASES = ["final raporunda", "final raporunun", "Ek-A", "EK-A"]
USABILITY_CRITERION = "Arayüz ekip dışından bir kişiyle denendi"


@pytest.fixture(scope="module")
def summaries() -> dict:
    return load_summaries()


@pytest.fixture(scope="module")
def security() -> dict:
    return json.loads(SECURITY_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def usability() -> dict:
    return json.loads(USABILITY_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def week9_document(summaries, security, usability, tmp_path_factory):
    timing = {"single_prediction_seconds": 0.04, "repeats": 20}
    path = build_report(summaries, CAPTAIN_ID, security, usability, timing).save(tmp_path_factory.mktemp("rapor") / "hafta9.docx")
    return Document(str(path))


@pytest.fixture(scope="module")
def text(week9_document) -> str:
    return document_text(week9_document)


def test_week9_report_contains_all_sections(text) -> None:
    assert [heading for heading in WEEK9_HEADINGS if heading not in text] == []


def test_week9_report_embeds_every_listed_figure_and_stays_short(week9_document, text) -> None:
    listed = len(EARLIER_FIGURES) + len(EVALUATION_FIGURES) + len(INTERFACE_FIGURES)

    assert len(week9_document.inline_shapes) == listed <= MAX_FIGURES
    assert len(text.split()) <= MAX_WORDS


def test_report_figures_exist_in_the_figures_folder() -> None:
    entries = [*EARLIER_FIGURES.values(), *EVALUATION_FIGURES.values(), *INTERFACE_FIGURES.values()]

    assert [name for name, _ in entries if not (FIGURES_DIR / name).exists()] == []


def test_week9_report_numbers_come_from_the_summaries(text, summaries) -> None:
    summary, week8 = summaries[9], summaries[8]

    assert format_number(summaries[2]["dataset_shape"]["rows"]) in text
    assert format_number(summaries[5]["feature_counts"]["tree"]) in text
    assert format_number(week8["split"]["train_rows"]) in text
    assert format_number(week8["test_metrics"]["selected"]["metrics"]["roc_auc"], 3) in text
    assert format_number(week8["time_based"]["roc_auc"], 3) in text
    assert format_number(summary["bundle"]["threshold"], 2) in text
    assert format_number(summary["demo_prediction"]["probability"] * 100, 1) in text
    for name in SHOWN_INVALID_EXAMPLES:
        assert summary["validation_examples"]["invalid"][name][0] in text


def test_acceptance_table_lists_all_thirteen_prd_criteria_with_evidence(week9_document, summaries) -> None:
    acceptance_table = next(table for table in week9_document.tables if [cell.text for cell in table.rows[0].cells] == ["No", "Kriter", "Durum", "Kanıt"])

    assert len(acceptance_table.rows) == len(ACCEPTANCE_CRITERIA) + 1
    for row, item in zip(acceptance_table.rows[1:], summaries[9]["acceptance_criteria"]):
        assert row.cells[1].text == item["criterion"] and row.cells[3].text == item["evidence"]


def test_week9_report_does_not_refer_to_a_separate_final_report(text) -> None:
    assert [phrase for phrase in SEPARATE_REPORT_PHRASES if phrase in text] == []


def test_no_placeholder_text_is_left_in_the_report(text) -> None:
    assert [mark for mark in PLACEHOLDER_MARKS if mark in text] == []


def test_week9_report_names_the_selected_captain(week9_document) -> None:
    info_rows = {row.cells[0].text: row.cells[1].text for row in week9_document.tables[0].rows}

    assert info_rows["Takım Kaptanı:"] == "Ömer NARÇİÇEĞİ (230260054)"


def test_week9_report_avoids_forbidden_phrases(text) -> None:
    assert [phrase for phrase in FORBIDDEN_PHRASES if phrase in text] == []


def test_usability_trial_is_reported_as_done_from_its_results(week9_document, text, usability) -> None:
    checklist = {row.cells[0].text: (row.cells[1].text, row.cells[2].text) for table in week9_document.tables[:3] for row in table.rows if len(row.cells) == 3}
    trial_table = next(table for table in week9_document.tables if table.rows[0].cells[0].text == "Görev")

    assert checklist[USABILITY_CRITERION] == ("√", "☐")
    assert [row.cells[0].text for row in trial_table.rows[1:]] == [task["task"] for task in usability["tasks"]]
    assert "FOG-4 kullanılabilirlik hedefi karşılandı" in text
    done_work = " ".join(row.cells[1].text for table in week9_document.tables if table.rows[0].cells[-1].text == "Yapılan Çalışma" for row in table.rows)
    assert "kişiyle denenmesi" in done_work


def test_usability_text_follows_the_trial_results(usability) -> None:
    helped = copy.deepcopy(usability)
    helped["tasks"][1]["completed_without_help"] = False
    helped["interface_errors"] = 1

    text = describe_usability(helped)

    assert "Yardım gerektiren görevler: örnek listeyi" in text and "1 hata görüldü" in text and "hedefi karşılanmadı" in text


def test_report_has_no_pending_work(text) -> None:
    assert [phrase for phrase in PENDING_WORK_PHRASES if phrase in text] == []


def test_acceptance_text_lists_unmet_criteria_or_confirms_all_are_met(summaries) -> None:
    all_met = copy.deepcopy(summaries[9])
    for item in all_met["acceptance_criteria"]:
        item["met"] = True
    one_unmet = copy.deepcopy(all_met)
    one_unmet["acceptance_criteria"][2]["met"] = False

    assert "tamamı karşılandı" in describe_acceptance(all_met)
    unmet_text = describe_acceptance(one_unmet)
    assert "12 tanesi karşılandı" in unmet_text and "test paketi temiz ortamda geçer" in unmet_text


def test_security_text_follows_the_findings(security) -> None:
    clean = {**security, "high": 0, "medium": 0}
    with_findings = {**security, "high": 1, "medium": 2}

    assert "bulgu çıkmadı" in describe_security(clean)
    assert "bir yüksek ve iki orta düzeyde bulgu çıktı" in describe_security(with_findings)


@pytest.mark.parametrize(("seconds", "verdict"), [(0.04, "altında kaldı"), (1.5, "üstüne çıktı")])
def test_timing_text_follows_the_one_second_limit(seconds, verdict) -> None:
    assert verdict in describe_timing({"single_prediction_seconds": seconds, "repeats": 20})
    assert describe_timing(None) == ""


def test_band_rule_text_uses_the_threshold_and_the_base_rate() -> None:
    text = band_rule_text({"threshold": 0.2435, "base_rate": 0.117})

    assert "en az 0,24" in text and "0,12 (eğitim verisindeki kabul oranı)" in text


def test_report_generation_stops_when_the_reloaded_model_does_not_match(summaries) -> None:
    changed = copy.deepcopy(summaries[9])
    changed["reload_matches_test"] = False

    with pytest.raises(ValueError, match="uyuşmuyor"):
        check_summary(changed)


def test_report_generation_stops_when_the_threshold_is_not_above_the_base_rate(summaries) -> None:
    changed = copy.deepcopy(summaries[9])
    changed["bundle"]["threshold"] = changed["bundle"]["base_rate"]

    with pytest.raises(ValueError, match="büyük olmalı"):
        check_summary(changed)


def test_week9_report_mentions_no_tool_commands(text) -> None:
    assert command_references(text) == []


def test_overall_verdicts_follow_the_summary_numbers(summaries, security, usability, tmp_path) -> None:
    changed = copy.deepcopy(summaries)
    changed[8]["test_metrics"]["selected"]["metrics"]["roc_auc"] = 0.70
    for row in changed[8]["error_profile"]["poutcome"]:
        row["false_negative_share"], row["true_positive_share"] = row["true_positive_share"], row["false_negative_share"]

    text = document_text(Document(str(build_report(changed, CAPTAIN_ID, security, usability).save(tmp_path / "hafta9.docx"))))

    assert "0,75 hedefini karşılamadı" in text
    assert "yakalamakta zorlanıyor" not in text
