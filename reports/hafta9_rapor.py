"""9. hafta raporunu üretir. Projenin son raporudur, ayrı bir final raporu yoktur.

Kullanım: python reports/hafta9_rapor.py --kaptan 230260054
Önce python run_all.py (ya da en az notebooks/build_model_kaydi.py) çalıştırılmalıdır. Rapor haftalık şablonu izler, 4. bölümde Hafta 2-8
çalışmalarının sonuçlarını kısaca özetler. Metindeki tüm sayılar ve sayıya dayalı hükümler hafta2-hafta9 özet dosyaları,
hafta9_guvenlik.json, hafta9_sure.json ve hafta9_kullanilabilirlik.json dosyalarından türetilir. Arayüz ekran görüntüleri
reports/figures/h9_arayuz_*.png dosyalarıdır. Bölüm 2 işaretleri taslaktır, teslimden önce takım kaptanı tarafından gözden geçirilmelidir.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from docx.shared import Cm

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reports.hafta4_rapor import REFERENCES as WEEK4_REFERENCES
from reports.hafta5_rapor import REFERENCES as WEEK5_REFERENCES
from reports.hafta6_rapor import LITERATURE_ROWS
from reports.hafta6_rapor import REFERENCES as WEEK6_REFERENCES
from reports.hafta8_rapor import NEXT_WEEK as WEEK8_PLAN
from reports.hafta8_rapor import REFERENCES as WEEK8_REFERENCES
from reports.hafta8_rapor import THRESHOLD_LABELS, describe_time_drop_hint, largest_gap, percent, threshold_text, top_variables
from src.config import CV_FOLDS, FOG1_MIN_ROC_AUC, LITERATURE_ROC_AUC, RANDOM_STATE, TEST_SIZE
from src.demo_data import EXAMPLE_LIST_SIZE
from src.formatting import format_number, format_percent, join_names
from src.modeling import LOGISTIC_REGRESSION, MODEL_LABELS, RANDOM_FOREST, STRATEGY_LABELS, XGBOOST
from src.report_docx import CAPTAIN_ROLE, TEAM, TEAM_PROCESS_CRITERIA, WeeklyReport, report_file_name
from src.report_text import METRIC_LABELS, Summary, decimal, lower_first, number_word

WEEK = 9
FIRST_WEEK = 2
CAPTAIN_DUTY = "Takım kaptanlığı ve haftalık raporun hazırlanması"
HAFTALIK_DIR = ROOT / "reports" / "haftalik"
SECURITY_PATH = HAFTALIK_DIR / "hafta9_guvenlik.json"
TIMING_PATH = HAFTALIK_DIR / "hafta9_sure.json"
USABILITY_PATH = HAFTALIK_DIR / "hafta9_kullanilabilirlik.json"
FIGURES_DIR = ROOT / "reports" / "figures"
OUTPUT_DIR = HAFTALIK_DIR
MILLISECONDS = 1000
MAX_PREDICTION_SECONDS = 1.0
PERCENT_POINT = 100
MODELS = [LOGISTIC_REGRESSION, RANDOM_FOREST, XGBOOST]
CV_TABLE_METRICS = ["pr_auc", "roc_auc"]
TOP_ASSOCIATION_COUNT = 3
TOP_IMPORTANCE_COUNT = 3
OVERALL_SECTION = "4.8"
LIMITATIONS_SECTION = f"{OVERALL_SECTION}.2"
ACCEPTANCE_SECTION = f"{OVERALL_SECTION}.4"
UNKNOWN_CATEGORY = "unknown"
# Raporda gösterilen geçersiz girdi mesajları. Diğerleri arayüzde ve testlerde görülür.
SHOWN_INVALID_EXAMPLES = ("aralık dışı sayı", "fazla alan (duration)")
# Yüksekliği genişliğine yakın ekran görüntüleri sayfayı doldurmasın diye daha dar basılır.
NARROW_FIGURE_WIDTH = Cm(12)

# Önceki haftaların raporlarında kullanılan şekiller, aynı açıklamalarla
EARLIER_FIGURES = {
    "effect_sizes": ("h3_etki_buyuklukleri.png", "Değişkenlerin hedefle ilişkisinin etki büyüklükleri"),
    "calibration": (
        "h7_kalibrasyon.png",
        "Kalibrasyon eğrileri: eşit sayıda müşteri içeren dilimlerde ortalama tahmin edilen olasılık ve gerçek kabul oranı (OOF tahminleri)",
    ),
}
EVALUATION_FIGURES = {
    "pr_roc": ("h8_test_pr_roc.png", "Test verisinde Precision-Recall ve ROC eğrileri"),
    "importance": ("h8_permutation_importance.png", "Permutation importance, ilk 10 değişken (test verisinde PR-AUC düşüşü)"),
}
# Arayüz ekran görüntüleri: gerçek modelle çalışan arayüzden alındı.
INTERFACE_FIGURES = {
    "overview": ("h9_arayuz_genel.png", "Arayüzün genel görünümü: kenar çubuğu, sekmeler, hazır örnek düğmeleri ve müşteri formu"),
    "result": ("h9_arayuz_sonuc.png", "Yüksek olasılıklı örnek müşteri için sonuç kartı: olasılık çubuğu ve kararı en çok etkileyen üç etken"),
    "factors": ("h9_arayuz_etkenler.png", "Aynı müşteri için tüm değişkenlerin etkisi ve \"ne olursa\" karşılaştırması"),
    "campaign": ("h9_arayuz_kampanya.png", "Kampanya planı: aranan müşteri sayısına göre beklenen kabul, model sırasıyla ve rastgele aramayla"),
    "performance": ("h9_arayuz_performans.png", "Model performansı sekmesi: test metrikleri, eşiğe göre sonuçlar, karışıklık matrisi ve kazanç tablosu"),
}
NARROW_FIGURES = {"h9_arayuz_genel.png", "h9_arayuz_etkenler.png", "h9_arayuz_performans.png", "h8_permutation_importance.png"}

USABILITY_CRITERION = "Arayüz ekip dışından bir kişiyle denendi"
# Kriterler 8. hafta raporunun "Gelecek Hafta Planı" tablosunda bu hafta için verilen görevlerden türetilmiştir.
# Kullanılabilirlik satırı deneme sonucundan işaretlenir.
PROGRESS_CRITERIA = [
    ("Final model kaydedildi ve yeniden yüklendiğinde aynı sonuçları verdi", True),
    ("Tahmin servisi hazırlandı", True),
    ("Girdi doğrulaması yapıldı, testleri yazıldı ve tahmin süresi ölçüldü", True),
    ("Streamlit arayüzü geliştirildi", True),
    ("Projenin tüm sonuçları bu raporda bir araya getirildi", True),
    ("Sunum hazırlandı", True),
]
# Final raporu ayrı bir belge olmadığından Hafta 8 planındaki o görev bu raporun hazırlanması olarak yazılır.
FINAL_REPORT_TASK = ("final raporunun tamamlanması", "proje sonuçlarının bu raporda bir araya getirilmesi")
DONE_THIS_WEEK = [(name, work.replace(*FINAL_REPORT_TASK)) for name, work in WEEK8_PLAN]

WORK_PACKAGES = [
    ("1", "Literatür Taraması ve Veri Seti Temini", "Tüm Ekip", "Tamamlandı"),
    ("2", "Veri Ön İşleme ve Temizleme", "Mustafa Emre KAPLAN", "Tamamlandı"),
    ("3", "Keşifsel Veri Analizi", "Mustafa Emre KAPLAN", "Tamamlandı"),
    ("4", "Makine Öğrenmesi Modellerinin Kurulması", "Ömer NARÇİÇEĞİ", "Tamamlandı"),
    ("5", "Model Eğitimi ve Optimizasyon", "Ömer NARÇİÇEĞİ", "Tamamlandı"),
    ("6", "Modellerin Test Edilmesi", "Mesut ASLAN", "Tamamlandı"),
    ("7", "Sonuçların Değerlendirilmesi ve Proje Raporunun Hazırlanması", "Tüm Ekip", "Tamamlandı"),
]


def merged_references() -> list[str]:
    """Hafta 4-8 raporlarının kaynakları, tekrarsız ve alfabetik."""
    seen: dict[str, None] = {}
    for reference in [*WEEK4_REFERENCES, *WEEK5_REFERENCES, *WEEK6_REFERENCES, *WEEK8_REFERENCES]:
        seen.setdefault(reference)
    return sorted(seen)


REFERENCES = merged_references()


def load_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def load_summaries(directory: Path = HAFTALIK_DIR) -> dict[int, Summary]:
    summaries = {}
    for week in range(FIRST_WEEK, WEEK + 1):
        path = directory / f"hafta{week}_ozet.json"
        if not path.exists():
            raise FileNotFoundError(f"{path} bulunamadı. İlgili haftanın analiz betiğini çalıştırın.")
        summaries[week] = json.loads(path.read_text(encoding="utf-8"))
    return summaries


def format_milliseconds(seconds: float) -> str:
    return f"{format_number(seconds * MILLISECONDS, 0)} milisaniye"


def figure(report: WeeklyReport, entry: tuple[str, str]) -> None:
    file_name, caption = entry
    if file_name in NARROW_FIGURES:
        report.add_figure(FIGURES_DIR / file_name, caption, NARROW_FIGURE_WIDTH)
        return
    report.add_figure(FIGURES_DIR / file_name, caption)


def met_text(met: bool) -> str:
    return "karşıladı" if met else "karşılamadı"


def band_rule_text(bundle: dict[str, Any]) -> str:
    """Olasılık bandı sınırlarını eğitim kabul oranı ve karar eşiğinden yazar."""
    threshold, base_rate = decimal(bundle["threshold"], 2), decimal(bundle["base_rate"], 2)
    return (
        f"yüksek band için olasılık en az {threshold} (karar eşiği), orta band için {base_rate} (eğitim verisindeki kabul oranı) ile "
        f"{threshold} arası, düşük band için {base_rate} altıdır"
    )


def describe_timing(timing: dict[str, Any] | None) -> str:
    if timing is None:
        return ""
    seconds = timing["single_prediction_seconds"]
    verdict = "altında kaldı" if seconds < MAX_PREDICTION_SECONDS else "üstüne çıktı"
    return (
        f" Kaydedilen gerçek modelle tek bir müşteri için olasılık, olasılık bandı ve etkenler ortalama {format_milliseconds(seconds)} içinde "
        f"hesaplandı ({timing['repeats']} tekrarın ortalaması). Bu süre 1 saniyelik sınırın {verdict}."
    )


def describe_acceptance(summary: Summary, table_location: str = f"{ACCEPTANCE_SECTION} başlığındaki tabloda") -> str:
    """Karşılanan kabul kriteri sayısını ve karşılanmayanları yazar. table_location kanıt tablosunun yerini söyler."""
    criteria = summary["acceptance_criteria"]
    unmet = [item["criterion"] for item in criteria if not item["met"]]
    met_count = len(criteria) - len(unmet)
    if not unmet:
        return f"PRD'deki {len(criteria)} kabul kriterinin tamamı karşılandı. Her kriterin kanıtı {table_location} verilmiştir."
    return (
        f"PRD'deki {len(criteria)} kabul kriterinin {met_count} tanesi karşılandı. Karşılanmayanlar: {join_names([lower_first(name) for name in unmet])}. "
        f"Kanıtlar {table_location} verilmiştir."
    )


def describe_security(security: dict[str, Any]) -> str:
    findings = security["high"] + security["medium"]
    outcome = (
        "Yüksek ve orta düzeyde bulgu çıkmadı."
        if findings == 0
        else f"{number_word(security['high'])} yüksek ve {number_word(security['medium'])} orta düzeyde bulgu çıktı. Bulgular düzeltilmeden rapor teslim edilmemelidir."
    )
    return f"Arayüz ve servis kodu için {security['method']} yapıldı. {outcome}"


def usability_passed(usability: dict[str, Any]) -> bool:
    return all(task["completed_without_help"] for task in usability["tasks"])


def describe_usability(usability: dict[str, Any]) -> str:
    """Deneme sonucunu görevlerden ve görülen hata sayısından yazar."""
    needed_help = [lower_first(task["task"]) for task in usability["tasks"] if not task["completed_without_help"]]
    tasks = "Görevlerin tamamı yardım almadan tamamlandı." if not needed_help else f"Yardım gerektiren görevler: {join_names(needed_help)}."
    errors = usability["interface_errors"]
    error_text = "Denemede arayüzde hata görülmedi." if errors == 0 else f"Denemede arayüzde {format_number(errors)} hata görüldü."
    verdict = "karşılandı" if usability_passed(usability) else "karşılanmadı"
    return f"{tasks} {error_text} Bu sonuçla FOG-4 kullanılabilirlik hedefi {verdict}."


def check_summary(summary: Summary) -> None:
    if not summary["reload_matches_test"]:
        raise ValueError("Yeniden yüklenen modelin test metrikleri Hafta 8 ile uyuşmuyor. Rapor üretilemez.")
    if summary["bundle"]["threshold"] <= summary["bundle"]["base_rate"]:
        raise ValueError("Karar eşiği eğitim kabul oranından büyük olmalı. Olasılık bandı tanımlanamaz.")


def model_name(selected: dict[str, Any]) -> str:
    calibration = "kalibre edilmiş" if selected["calibrated"] else "kalibre edilmemiş"
    return f"{MODEL_LABELS[selected['model']]} ({STRATEGY_LABELS[selected['strategy']].lower()}, {calibration})"


def add_abstract(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    shape, target, selected = summaries[2]["dataset_shape"], summaries[2]["target_pct"], summaries[7]["selected"]
    week8 = summaries[8]
    metrics = week8["test_metrics"]["selected"]["metrics"]
    first_gain = week8["gain_table"][0]
    report.add_heading("ÖZET")
    report.add_paragraph(
        f"Bu çalışmada bir bankanın vadeli mevduat kampanyasında müşterilerin teklifi kabul etme olasılığı tahmin edildi. Veri seti "
        f"{format_number(shape['rows'])} kayıt içerir ve kabul oranı {format_percent(target['yes'] / 100)} olduğu için sınıflar dengesizdir. "
        f"Lojistik Regresyon, Rastgele Orman ve XGBoost {CV_FOLDS} katlı çapraz doğrulamayla karşılaştırıldı ve final model {model_name(selected)} oldu. "
        f"Test verisinde ROC-AUC {decimal(metrics['roc_auc'])}, PR-AUC {decimal(metrics['pr_auc'])} bulundu. Müşteriler olasılığa göre sıralanıp ilk "
        f"{format_percent(first_gain['fraction'], 0)} arandığında kabul edenlerin {format_percent(first_gain['capture_rate'], 1)} yakalanıyor. Zamana göre "
        f"ayrılmış testte ROC-AUC {decimal(week8['time_based']['roc_auc'])} olduğundan modelin farklı bir döneme genellemesi sınırlıdır."
    )
    report.add_paragraph(
        "Model, girdiyi doğrulayan bir tahmin servisine ve Streamlit arayüzüne bağlandı. Arayüz ekip dışından bir kişiyle denendi. "
        f"{describe_acceptance(summaries[9])}"
    )


def add_introduction(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    shape = summaries[2]["dataset_shape"]
    report.add_heading("1. GİRİŞ")
    report.add_box([
        "Bir bankanın vadeli mevduat kampanyasında müşterilerin yalnızca küçük bir kısmı teklifi kabul ediyor. Bu projede, arama "
        "yapılmadan önce bilinen müşteri bilgilerinden kabul olasılığını tahmin eden bir makine öğrenmesi modeli geliştirildi. "
        f"Veri seti UCI Bank Marketing deposundaki bank-full.csv dosyasıdır ve {format_number(shape['rows'])} kayıt, {shape['cols']} sütun içerir.",
        "Dokuzuncu haftada final model kaydedildi, tahmin servisi ile Streamlit arayüzü hazırlandı ve arayüz ekip dışından bir kişiyle "
        "denendi. Bu rapor projenin son raporudur. Önceki haftaların sonuçları da 4. bölümde kısaca özetlenmiştir.",
    ])


def add_goals(report: WeeklyReport, week8: Summary) -> None:
    roc_met = week8["test_metrics"]["selected"]["metrics"]["roc_auc"] >= FOG1_MIN_ROC_AUC
    status = "Tüm hedefler tamamlanmıştır." if roc_met else "ROC-AUC hedefi dışındaki hedefler tamamlanmıştır."
    report.add_heading("1.1. Amaç ve Hedefler")
    report.add_labeled_box([
        ("Amaç:", "Bankanın hedef kitlesini doğru analiz ederek pazarlama kampanyalarının başarı oranını artıracak ve maliyetleri "
                  "düşürecek ölçülebilir bir makine öğrenmesi tahmin modeli ortaya koymaktır."),
        ("Hedefler:", "Veri setini temin edip doğrulamak (2. hafta), değişkenlerin hedefle ilişkisini incelemek (3. hafta), ön işleme "
                      "adımlarını kurmak (4. ve 5. hafta), üç modeli çapraz doğrulamayla eğitip sınıf dengesizliği yöntemlerini ve "
                      "hiperparametreleri karşılaştırmak (6. ve 7. hafta), test verisinde ROC-AUC değeri en az "
                      f"{decimal(FOG1_MIN_ROC_AUC, 2)} olan bir model elde etmek (8. hafta) ve modeli basit bir arayüzle kullanılabilir hâle "
                      "getirmek (9. hafta). Sınıflar dengesiz olduğu için modeller yalnızca Accuracy ile değil, Precision, Recall, F1-Score, "
                      f"ROC-AUC ve PR-AUC ile de değerlendirildi. {status}"),
    ])


def add_method(report: WeeklyReport, week8: Summary) -> None:
    report.add_heading("2. YÖNTEM")
    report.add_box([
        f"Çalışma CRISP-DM sürecini izledi (Wirth ve Hipp, 2000). Veri, hedef oranı korunarak {format_percent(1 - TEST_SIZE, 0)} eğitim ve "
        f"{format_percent(TEST_SIZE, 0)} test olarak ayrıldı ve test verisi final değerlendirmeye kadar kilitli tutuldu. Model seçimi, "
        f"hiperparametre araması ve karar eşiği seçimi yalnızca eğitim verisinde {CV_FOLDS} katlı katmanlı çapraz doğrulamayla yapıldı. Ön "
        "işleme adımları Pipeline içinde tanımlandı ve yalnızca eğitim katmanına fit edildi. Sınıflar dengesiz olduğu için başarı PR-AUC, "
        f"ROC-AUC, Recall ve F1-Score ile ölçüldü. random_state her yerde {RANDOM_STATE} değerindedir.",
        f"Final model {format_number(week8['split']['train_rows'])} kayıtlık tüm eğitim verisinde yeniden eğitildi ve karar eşiği, eğitim "
        "kabul oranı ve etken analizi için referans değerlerle birlikte joblib ile kaydedildi. Tahmin servisinin girdisi Pydantic ile "
        "doğrulanır. Geçerli değerler ham veriden çıkarıldı, modelde olmayan alanlar, örneğin duration, reddedilir ve hata mesajları Türkçedir.",
        "Kararı etkileyen etkenleri bulmak için müşterinin her değişkeni sırayla eğitim verisindeki tipik değerle (kategorikte en sık "
        "değer, sayısalda medyan) değiştirilir ve olasılıktaki değişime bakılır. Arayüz Streamlit ile yazıldı ve iş mantığı içermez. "
        "Hesaplar src klasöründeki test edilmiş modüllerdedir.",
    ])
    report.add_heading("2.1. İlgili Çalışmalar")
    report.add_table(
        "SMOTE ve sınıf dengesizliği üzerine incelenen çalışmalar",
        ["Çalışma", "Yöntem ve veri", "Bulgu"],
        LITERATURE_ROWS,
        [3.2, 6.8, 6.0],
    )
    report.add_paragraph(
        "Moro vd. (2014) çalışması bank-full.csv'den daha geniş bir veri sürümü kullanır ve kayan pencereyle değerlendirme yapar. "
        f"Bu yüzden {decimal(LITERATURE_ROC_AUC)} AUC değeriyle karşılaştırma yalnızca göstergedir."
    )


def add_project_management(report: WeeklyReport) -> None:
    report.add_heading("3. PROJE YÖNETİMİ")
    report.add_heading("3.1. Takım Üyeleri Tanımı")
    member_rows = []
    for number, member in enumerate(TEAM, start=1):
        role = f"{CAPTAIN_ROLE} / {member.role}" if member == report.captain else member.role
        member_rows.append([str(number), member.student_id, member.full_name, role])
    report.add_table("Takım üyeleri", ["Üye No", "Numara", "Adı Soyadı", "Görevi"], member_rows, [1.5, 2.5, 4.5, 7.5])
    report.add_heading("3.2. Görev Dağılımı")
    report.add_table(
        "İş paketleri ve durumları",
        ["İP No", "İş Paketinin Adı ve Hedefleri", "Görevlendirilen Takım Üyesi", "Durum"],
        [list(row) for row in WORK_PACKAGES],
        [1.3, 7.2, 4.3, 3.2],
    )
    report.add_heading("3.3. Bu Hafta Yapılan Çalışmalar")
    done_rows = [
        [name, f"{CAPTAIN_DUTY}, {lower_first(work)}" if name == report.captain.full_name else work]
        for name, work in DONE_THIS_WEEK
    ]
    report.add_table("Bu hafta yapılan çalışmalar", ["Takım Üyesi", "Yapılan Çalışma"], done_rows, [4.5, 11.5])
    report.add_heading("3.4. Proje Sonrası")
    report.add_paragraph(
        "Dokuzuncu hafta projenin son haftasıdır ve planlanan tüm işler tamamlanmıştır. "
        f"{LIMITATIONS_SECTION} başlığında belirtilen sınırlılıklar, özellikle zamana göre ayrılmış testteki düşüş, sonraki bir çalışmada ele alınabilir."
    )


def add_data_understanding(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    week2, chi_square = summaries[2], summaries[3]["chi_square"]
    ranked = sorted(chi_square, key=lambda column: chi_square[column]["cramers_v"], reverse=True)
    listing = join_names([f"{column} ({decimal(chi_square[column]['cramers_v'])})" for column in ranked[:TOP_ASSOCIATION_COUNT]])
    unknown = {column: count for column, count in week2["unknown_counts"].items() if count > 0}
    duplicates = week2["duplicate_rows"]
    duplicate_text = "Veri setinde tekrar eden satır bulunmadı." if duplicates == 0 else f"Veri setinde {format_number(duplicates)} tekrar eden satır bulundu."
    report.add_heading("4.1. Veri Anlama")
    report.add_paragraph(
        f"{duplicate_text} unknown değeri "
        f"{join_names([f'{column} ({format_number(count)} kayıt)' for column, count in unknown.items()])} değişkenlerinde görülür ve eksik "
        "veri sayılmadan ayrı bir kategori olarak tutuldu. pdays değişkeninde -1 müşterinin daha önce aranmadığını gösterir ve kayıtların "
        f"{format_percent(week2['pdays_minus_one_pct'] / 100, 1)} bu değeri taşır. duration değişkeni görüşme bittikten sonra bilindiği için "
        f"modelden çıkarıldı. Ki-kare testine göre hedefle en güçlü ilişki Cramér's V değeriyle {listing} değişkenlerinde görüldü."
    )
    figure(report, EARLIER_FIGURES["effect_sizes"])


def add_data_preparation(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    counts = summaries[5]["feature_counts"]
    report.add_heading("4.2. Veri Hazırlama")
    report.add_paragraph(
        "pdays değişkenindeki -1 değeri 0 yapıldı ve müşterinin daha önce aranıp aranmadığı was_contacted_before adlı yeni bir "
        "değişkenle gösterildi. Kategorik değişkenlere One-Hot Encoding uygulandı ve unknown ayrı bir kategori olarak bırakıldı. Lojistik "
        "Regresyon için balance, campaign ve previous değişkenlerine log dönüşümü, bütün sayısal değişkenlere standartlaştırma uygulandı. "
        f"Ağaç modelleri bu adımları kullanmayan ayrı bir dalla çalıştı. Ön işleme sonunda Lojistik Regresyon için {counts[LOGISTIC_REGRESSION]}, "
        f"ağaç modelleri için {counts['tree']} sütun oluştu."
    )


def describe_best_strategies(best_by_model: dict[str, str]) -> str:
    strategies = set(best_by_model.values())
    if len(strategies) == 1:
        return f"üç modelde de {STRATEGY_LABELS[strategies.pop()].lower()} oldu"
    return ", ".join(f"{MODEL_LABELS[model]} için {STRATEGY_LABELS[strategy].lower()}" for model, strategy in best_by_model.items()) + " oldu"


def describe_tuning(week7: Summary) -> str:
    selected = week7["selected"]
    candidate = next(item for item in week7["candidates"] if item["model"] == selected["model"] and item["strategy"] == selected["strategy"])
    default, tuned = candidate["default"]["summary"]["pr_auc"]["mean"], candidate["tuned"]["summary"]["pr_auc"]["mean"]
    change = "çıktı" if tuned > default else "indi"
    return (
        f"Rastgele hiperparametre aramasından sonra {MODEL_LABELS[selected['model']]} için PR-AUC ortalaması {decimal(default)} değerinden "
        f"{decimal(tuned)} değerine {change}."
    )


def add_modeling(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    week5, week6, week7 = summaries[5], summaries[6], summaries[7]
    report.add_heading("4.3. Modelleme")
    report.add_table(
        f"Üç modelin {CV_FOLDS} katlı çapraz doğrulama sonuçları (ortalama ± standart sapma)",
        ["Metrik", "Referans model", *[MODEL_LABELS[model] for model in MODELS]],
        [
            [METRIC_LABELS[metric], *[f"{decimal(week5['models'][model]['summary'][metric]['mean'])} ± {decimal(week5['models'][model]['summary'][metric]['std'])}" for model in ["baseline", *MODELS]]]
            for metric in CV_TABLE_METRICS
        ],
        [2.6, 3.4, 3.4, 3.2, 3.4],
    )
    report.add_paragraph(
        "Sınıf dengesizliği için sınıf ağırlığı, SMOTE ve eşik ayarlama karşılaştırıldı. SMOTE yalnızca eğitim katmanlarına uygulandı. "
        f"PR-AUC değerine göre en iyi strateji {describe_best_strategies(week6['best_by_model'])}. {describe_tuning(week7)} Final model "
        f"{model_name(week7['selected'])} oldu. Karar eşiği, eğitim verisinin çapraz doğrulama dışı tahminlerinde F1-Score değerini en yüksek "
        f"yapan değer olarak {threshold_text(summaries[9]['bundle']['threshold'])} seçildi. Kalibre edilmiş bir modelde tahmin edilen olasılık, o "
        "olasılığı alan müşteriler arasındaki gerçek kabul oranına yakındır. Arayüzdeki kampanya planı bu özelliğe dayanır."
    )
    figure(report, EARLIER_FIGURES["calibration"])


def add_test_results(report: WeeklyReport, week8: Summary) -> None:
    evaluations, fog1 = week8["test_metrics"], week8["fog1"]
    metrics = evaluations["selected"]["metrics"]
    report.add_heading("4.4.1. Final Modelin Test Sonuçları")
    report.add_table(
        "Test verisinde üç eşikte metrikler",
        ["Eşik türü", "Eşik", "Accuracy", "Precision", "Recall", "F1-Score"],
        [
            [THRESHOLD_LABELS[key], threshold_text(item["threshold"]), *[decimal(item["metrics"][name]) for name in ("accuracy", "precision", "recall", "f1")]]
            for key, item in evaluations.items()
        ],
        [4.8, 1.8, 2.3, 2.4, 2.3, 2.4],
    )
    report.add_paragraph(
        f"Test ROC-AUC değeri {decimal(metrics['roc_auc'])} ile {decimal(FOG1_MIN_ROC_AUC, 2)} hedefini {met_text(metrics['roc_auc'] >= FOG1_MIN_ROC_AUC)}. "
        f"PR-AUC hedefi referans modelin kabul oranının iki katı ({decimal(fog1['pr_auc_target'])}) olarak belirlenmişti ve test PR-AUC değeri "
        f"{decimal(metrics['pr_auc'])} ile bu hedefi {met_text(metrics['pr_auc'] >= fog1['pr_auc_target'])}. ROC-AUC ve PR-AUC eşikten bağımsızdır."
    )
    figure(report, EVALUATION_FIGURES["pr_roc"])


def add_confusion_and_gain(report: WeeklyReport, week8: Summary) -> None:
    counts, selected = week8["confusion"], week8["test_metrics"]["selected"]
    first = week8["gain_table"][0]
    report.add_heading("4.4.2. Karmaşıklık Matrisi ve Kazanç Tablosu")
    report.add_table(
        f"Seçilen eşikte ({threshold_text(selected['threshold'])}) test verisi karmaşıklık matrisi",
        ["Gerçek sınıf", "Kabul etmez olarak tahmin", "Kabul eder olarak tahmin"],
        [
            ["Kabul etmez", format_number(counts["tn"]), format_number(counts["fp"])],
            ["Kabul eder", format_number(counts["fn"]), format_number(counts["tp"])],
        ],
        [4.0, 6.0, 6.0],
    )
    report.add_table(
        "Müşteriler kabul olasılığına göre sıralanıp ilk dilimler arandığında yakalanan kabul edenler",
        ["Aranan pay", "Aranan müşteri", "Yakalanan kabul eden", "Yakalama oranı", "Lift"],
        [
            [format_percent(row["fraction"], 0), format_number(row["contacted"]), format_number(row["captured_positives"]), percent(row["capture_rate"]), decimal(row["lift"], 2)]
            for row in week8["gain_table"]
        ],
        [2.6, 3.4, 3.8, 3.4, 2.8],
    )
    report.add_paragraph(
        f"Seçilen eşikte testteki {format_number(counts['tp'] + counts['fn'])} kabul eden müşterinin {format_number(counts['tp'])} tanesi yakalandı, "
        f"{format_number(counts['fn'])} tanesi kaçırıldı ve kabul etmeyecek {format_number(counts['fp'])} müşteri de arama listesine alındı. Olasılığı en "
        f"yüksek {format_percent(first['fraction'], 0)} müşteri arandığında kabul edenlerin {percent(first['capture_rate'])} yakalanıyor ve bu, rastgele "
        f"aramaya göre {decimal(first['lift'], 2)} kat verimlidir."
    )


def add_time_based(report: WeeklyReport, week8: Summary) -> None:
    time_based, random_roc = week8["time_based"], week8["test_metrics"]["selected"]["metrics"]["roc_auc"]
    direction = "düştü" if time_based["roc_auc"] < random_roc else "yükseldi"
    report.add_heading("4.4.3. Zamana Göre Ayrılmış Test")
    report.add_paragraph(
        f"Veri dosyası tarih sırasında olduğu için final yapılandırma ilk {format_number(time_based['train_rows'])} satırda eğitilip son "
        f"{format_number(time_based['test_rows'])} satırda da ölçüldü. ROC-AUC {decimal(time_based['roc_auc'])} bulundu ve rastgele testteki "
        f"{decimal(random_roc)} değerine göre {direction}. Eğitim kısmındaki kabul oranı {percent(time_based['train_positive_rate'])}, test kısmındaki "
        f"{percent(time_based['test_positive_rate'])} olduğundan iki dönemin yapısı farklıdır. Son kısmın {format_number(time_based['overlap_with_random_test'])} "
        "kaydı rastgele test setinde de bulunduğundan bu sonuç bağımsız ikinci bir test sayılmamalıdır."
    )


def add_importance(report: WeeklyReport, week8: Summary) -> None:
    overlap = week8["importance_overlap_top5"]
    shared = (
        f"Permutation importance ve Lojistik Regresyon katsayılarının ilk beş değişkeni arasında {number_word(overlap['count'])} ortak değişken bulundu."
        if overlap["count"] else "Permutation importance ve Lojistik Regresyon katsayılarının ilk beş değişkeni arasında ortak değişken bulunmadı."
    )
    report.add_heading("4.4.4. Değişken Önemleri")
    report.add_paragraph(
        "Permutation importance, her değişken karıştırıldığında test verisindeki PR-AUC değerinin ne kadar düştüğüyle ölçüldü. En önemli "
        f"değişkenler {join_names(top_variables(week8, TOP_IMPORTANCE_COUNT))} oldu. {shared}"
    )
    figure(report, EVALUATION_FIGURES["importance"])


def add_evaluation(report: WeeklyReport, week8: Summary) -> None:
    report.add_heading("4.4. Değerlendirme")
    report.add_paragraph(
        f"Final model test verisinde ({format_number(week8['split']['test_rows'])} kayıt) yalnızca bir kez, Hafta 8'de değerlendirildi."
    )
    add_test_results(report, week8)
    add_confusion_and_gain(report, week8)
    add_time_based(report, week8)
    add_importance(report, week8)


def add_service(report: WeeklyReport, summary: Summary, timing: dict[str, Any] | None, section: str) -> None:
    bundle, demo, invalid = summary["bundle"], summary["demo_prediction"], summary["validation_examples"]["invalid"]
    range_message, extra_message = (" ".join(invalid[name]) for name in SHOWN_INVALID_EXAMPLES)
    report.add_heading(f"{section}. Model Kaydı ve Tahmin Servisi")
    report.add_paragraph(
        "Kaydedilen model yeniden yüklendiğinde test verisinde aynı olasılıkları verdi ve metrikler Hafta 8 sonuçlarıyla dört ondalık "
        "basamağa kadar uyuştu. Tahmin servisi bir müşterinin 15 bilgisini alır, kabul olasılığını, kararı, olasılık bandını ve kararı "
        f"etkileyen etkenleri döndürür. Olasılık bandında {band_rule_text(bundle)}.{describe_timing(timing)}"
    )
    report.add_table(
        "Örnek müşteri için tahmin çıktısı",
        ["Çıktı", "Değer"],
        [
            ["Kabul olasılığı", format_percent(demo["probability"], 1)],
            ["Karar", "Kabul eder" if demo["will_accept"] else "Kabul etmez"],
            ["Olasılık bandı", demo["band"]],
            *[
                [f"Etken {rank}", f"{factor['feature']}: olasılığı {decimal(abs(factor['effect']) * PERCENT_POINT, 1)} puan {factor['direction']}"]
                for rank, factor in enumerate(demo["top_factors"], start=1)
            ],
        ],
        [4.0, 12.0],
    )
    report.add_paragraph(
        "Geçersiz girdide servis hangi alanın neden geçersiz olduğunu Türkçe söyler. Aralık dışı bir yaş için verilen mesaj "
        f"\"{range_message}\", modelde olmayan duration alanı için verilen mesaj \"{extra_message}\" şeklindedir."
    )


def add_interface(report: WeeklyReport, usability: dict[str, Any], section: str) -> None:
    report.add_heading(f"{section}. Arayüz")
    report.add_paragraph(
        "Arayüz üç sekmeden oluşur: tek müşteri, liste sırala ve model performansı. Kenar çubuğunda model, karar eşiği ve olasılık "
        "bantlarının açıklaması yer alır. Olasılığı artıran etkenler mavi, azaltanlar kırmızıyla gösterilir ve her renk bir yazıyla "
        "birlikte kullanılır."
    )
    figure(report, INTERFACE_FIGURES["overview"])
    report.add_heading(f"{section}.1. Tek Müşteri Tahmini")
    report.add_paragraph(
        "Form müşteri, finansal durum ve kampanya bilgileri olarak üç grupta toplandı ve seçenekler Türkçedir. Formun üstündeki üç düğme "
        "formu test kısmından seçilmiş gerçek bir müşteriyle doldurur. Sonuç kartında kabul olasılığı, karar, olasılık bandı ve kararı en "
        "çok etkileyen üç etken gösterilir."
    )
    figure(report, INTERFACE_FIGURES["result"])
    report.add_paragraph(
        "Kartın altında bütün değişkenlerin etkisi grafikle verilir. \"Ne olursa?\" bölümünde iletişim türü ya da arama sayısı "
        "değiştirildiğinde olasılığın nasıl değiştiği gösterilir. Bu karşılaştırma modelin veriden öğrendiği ilişkiyi gösterir ve "
        "neden-sonuç ilişkisi olarak yorumlanmamalıdır."
    )
    figure(report, INTERFACE_FIGURES["factors"])
    report.add_heading(f"{section}.2. Liste Sıralama ve Kampanya Planı")
    report.add_paragraph(
        "Liste sırala sekmesinde bank-full.csv düzenindeki bir CSV dosyası yüklenir ya da test kısmından seçilen "
        f"{format_number(EXAMPLE_LIST_SIZE)} müşterilik örnek liste kullanılır. Geçerli satırlar olasılığa göre sıralanır, geçersiz satırların "
        "nedeni Türkçe yazılır ve sonuç CSV olarak indirilebilir. Kampanya planında aranacak müşteri sayısı kaydırıcıyla seçilir. "
        "Olasılıklar kalibre edildiği için seçilen müşterilerin olasılıkları toplamı beklenen kabul sayısını verir ve bu sayı aynı sayıda "
        "müşterinin rastgele arandığı durumla karşılaştırılır."
    )
    figure(report, INTERFACE_FIGURES["campaign"])
    report.add_heading(f"{section}.3. Model Performansı Sekmesi")
    report.add_paragraph(
        "Bu sekmede test sonuçları, karışıklık matrisi, kazanç tablosu, değişken önemleri ve sınırlılıklar notu yer alır. Sayılar arayüz "
        "kodunda yazılı değildir, hafta8_ozet.json dosyasından okunur."
    )
    figure(report, INTERFACE_FIGURES["performance"])
    report.add_heading(f"{section}.4. Kullanılabilirlik Denemesi")
    report.add_paragraph(
        f"Arayüz {lower_first(usability['participant'])} ile denendi. Kişiden aşağıdaki {number_word(len(usability['tasks']))} görevi yardım "
        "almadan yapması istendi."
    )
    report.add_table(
        "Kullanılabilirlik denemesindeki görevler ve sonuçları",
        ["Görev", "Yardımsız tamamlandı", "Süre"],
        [[task["task"], "Evet" if task["completed_without_help"] else "Hayır", f"yaklaşık {task['minutes']} dakika"] for task in usability["tasks"]],
        [9.0, 3.5, 3.5],
    )
    report.add_paragraph(describe_usability(usability))


def add_tests_and_security(report: WeeklyReport, security: dict[str, Any], section: str) -> None:
    report.add_heading(f"{section}. Testler ve Güvenlik İncelemesi")
    report.add_paragraph(
        "Tahmin servisi, hesaplama modülleri ve arayüz için otomatik testler yazıldı. Arayüz testleri Streamlit'in test aracıyla (AppTest) "
        "örnek düğmelerinin formu doldurduğunu, kampanya planındaki sayıların hesaplama modülüyle aynı olduğunu ve model performansı "
        f"sekmesindeki sayıların özet dosyasıyla aynı olduğunu doğrular. {describe_security(security)} Kapsam dışı kalan konu: "
        f"{lower_first(security['not_covered'])}"
    )


def add_overall(report: WeeklyReport, summaries: dict[int, Summary], section: str) -> None:
    week8, week9 = summaries[8], summaries[9]
    metrics, counts = week8["test_metrics"]["selected"]["metrics"], week8["confusion"]
    missed_share = counts["fn"] / (counts["fn"] + counts["tp"])
    poutcome_gap = largest_gap(week8["error_profile"]["poutcome"])
    time_based = week8["time_based"]
    scored_contacts = [row for row in week8["group_metrics"]["contact"] if row["pr_auc"] is not None]
    weakest_contact = min(scored_contacts, key=lambda row: row["pr_auc"])
    missed_more = poutcome_gap["false_negative_share"] > poutcome_gap["true_positive_share"]
    gap_direction = "yüksektir" if missed_more else "düşüktür"
    # Yorum yalnızca kaçırılanlarda fazla olan kategori unknown ise yazılır: unknown önceki kampanya bilgisinin olmadığını gösterir.
    gap_reading = (
        " Model, önceki kampanya bilgisi olmayan müşterilerde kabul edenleri yakalamakta zorlanıyor."
        if missed_more and poutcome_gap["category"] == UNKNOWN_CATEGORY else ""
    )
    report.add_heading(f"{section}. Projenin Genel Değerlendirmesi")
    report.add_heading(f"{section}.1. Sonuçlar")
    report.add_paragraph(
        f"Final model test verisinde ROC-AUC {decimal(metrics['roc_auc'])} değerine ulaştı ve {decimal(FOG1_MIN_ROC_AUC, 2)} hedefini "
        f"{met_text(metrics['roc_auc'] >= FOG1_MIN_ROC_AUC)}. Test PR-AUC değeri {decimal(metrics['pr_auc'])} oldu. Seçilen eşikte kabul eden müşterilerin "
        f"{format_percent(1 - missed_share, 1)} yakalandı, arama listesine alınanların {format_percent(metrics['precision'], 1)} gerçekten kabul etti. En "
        f"önemli değişkenler {join_names(top_variables(week8, TOP_IMPORTANCE_COUNT))} olarak bulundu. Model kaydedildi, yeniden yüklendiğinde aynı "
        "sonuçları verdi ve arayüz üzerinden tek müşteri ya da liste için kullanılabilir hâle getirildi."
    )
    report.add_heading(f"{section}.2. Sınırlılıklar")
    report.add_paragraph(
        f"Zamana göre ayrılmış testte ROC-AUC {decimal(time_based['roc_auc'])} bulundu ve rastgele testteki {decimal(metrics['roc_auc'])} değerinin altında kaldı. "
        f"Bu iki değerlendirme birbirinden bağımsız değildir ve eğitim ile test kısmındaki kabul oranları farklıdır.{describe_time_drop_hint(week8)}"
    )
    report.add_paragraph(
        f"Kabul eden müşterilerin {format_percent(missed_share, 1)} kaçırıldı. Kaçırılan kabul edenlerde önceki kampanya sonucu {poutcome_gap['category']} olan "
        f"müşterilerin payı yakalananlardan {gap_direction}: poutcome değişkeninde bu kategorinin payı kaçırılanlarda {percent(poutcome_gap['false_negative_share'])}, "
        f"yakalananlarda {percent(poutcome_gap['true_positive_share'])} bulundu.{gap_reading} İletişim türüne göre en düşük test PR-AUC değeri "
        f"{weakest_contact['group']} grubunda ({decimal(weakest_contact['pr_auc'])}, kabul oranı {percent(weakest_contact['positive_rate'])}) görüldü."
    )
    report.add_paragraph(
        "Kampanya planındaki beklenen kabul sayısı olasılıkların kalibre olmasına dayanır. Zamana göre ayrılmış testte eğitim dönemindeki "
        f"kabul oranı {percent(time_based['train_positive_rate'])}, test dönemindeki {percent(time_based['test_positive_rate'])} "
        "bulundu. Kabul oranının değiştiği bir dönemde beklenen kabul sayısı gerçek sayıdan sapabilir."
    )
    report.add_heading(f"{section}.3. Öneriler")
    report.add_paragraph(
        "Model seçimi ve hiperparametre araması zamana göre ayrılmış doğrulama düzeniyle tekrarlanabilir. Böylece modelin farklı bir döneme "
        "genellemesi doğrudan ölçülür. Önceki kampanya bilgisi olmayan müşteriler için ek değişkenler toplanabilir. Karar eşiği, bir aramanın "
        "maliyeti ile bir kabulün getirisi bilindiğinde maliyet temelli seçilebilir. Model kullanıma alınırsa kabul oranı ve olasılık "
        "dağılımı düzenli olarak izlenmeli, kalibrasyon yeni dönemin verisiyle yenilenmelidir."
    )
    report.add_heading(f"{section}.4. Kabul Kriterleri")
    report.add_paragraph(describe_acceptance(week9, "aşağıdaki tabloda"))
    report.add_table(
        "PRD kabul kriterleri, durumları ve kanıtları",
        ["No", "Kriter", "Durum", "Kanıt"],
        [
            [str(number), item["criterion"], "Karşılandı" if item["met"] else "Karşılanmadı", item["evidence"]]
            for number, item in enumerate(week9["acceptance_criteria"], start=1)
        ],
        [1.0, 5.0, 2.3, 7.7],
    )


def build_report(
    summaries: dict[int, Summary],
    captain_id: str,
    security: dict[str, Any],
    usability: dict[str, Any],
    timing: dict[str, Any] | None = None,
) -> WeeklyReport:
    summary, week8 = summaries[9], summaries[8]
    check_summary(summary)
    report = WeeklyReport(week=WEEK, captain_id=captain_id)
    # Ekip süreci işaretleri taslaktır. Kaptan teslimden önce gerçek duruma göre değiştirmelidir.
    report.add_captain_form(
        team_process=[(criterion, True) for criterion in TEAM_PROCESS_CRITERIA],
        progress=[*PROGRESS_CRITERIA, (USABILITY_CRITERION, usability_passed(usability))],
    )
    report.add_title_block()
    add_abstract(report, summaries)
    add_introduction(report, summaries)
    add_goals(report, week8)
    add_method(report, week8)
    add_project_management(report)
    report.add_heading("4. TEORİ VE SONUÇLAR")
    report.add_box([
        "Müşterilerin durumları, sosyoekonomik özellikleri ve geçmiş bankacılık alışkanlıkları, pazarlama kampanyalarına verecekleri "
        "yanıtı doğrudan etkilemektedir. Bu bölümde bu ilişkiyi yakalayan modelin geliştirilmesi veri anlamadan başlanarak özetlenmiş, "
        "modelin yeni müşteriler için kullanılabilir hâle getirilmesi anlatılmıştır.",
    ])
    add_data_understanding(report, summaries)
    add_data_preparation(report, summaries)
    add_modeling(report, summaries)
    add_evaluation(report, week8)
    add_service(report, summary, timing, "4.5")
    add_interface(report, usability, "4.6")
    add_tests_and_security(report, security, "4.7")
    add_overall(report, summaries, OVERALL_SECTION)
    report.add_links()
    report.add_references(REFERENCES)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="9. hafta raporunu .docx olarak üretir.")
    parser.add_argument("--kaptan", required=True, help="Bu haftanın takım kaptanının öğrenci numarası")
    args = parser.parse_args()
    security = json.loads(SECURITY_PATH.read_text(encoding="utf-8"))
    usability = json.loads(USABILITY_PATH.read_text(encoding="utf-8"))
    report = build_report(load_summaries(), args.kaptan, security, usability, load_json(TIMING_PATH))
    output_path = report.save(OUTPUT_DIR / report_file_name(WEEK))
    print(f"Rapor oluşturuldu: {output_path}")


if __name__ == "__main__":
    main()
