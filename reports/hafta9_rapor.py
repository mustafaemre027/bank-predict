"""9. hafta raporunu üretir. Projenin son raporudur, ayrı bir final raporu yoktur.

Kullanım: python reports/hafta9_rapor.py --kaptan 230260054
Önce python run_all.py (ya da en az notebooks/build_model_kaydi.py) çalıştırılmalıdır. Rapor haftalık şablonu izler, 4. bölümde Hafta 2-8
çalışmalarının sonuçlarını da bir araya getirir. Metindeki tüm sayılar ve sayıya dayalı hükümler hafta2-hafta9 özet dosyaları,
hafta9_guvenlik.json ve hafta9_sure.json dosyalarından türetilir. Arayüz ekran görüntüleri reports/figures/h9_arayuz_*.png dosyalarıdır.
Kullanılabilirlik denemesi gibi insan işleri "yapılacaktır" diye yazılır. Bölüm 2 işaretleri taslaktır, teslimden önce takım kaptanı
tarafından gözden geçirilmelidir.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reports.hafta4_rapor import PREPROCESSING_STEPS
from reports.hafta4_rapor import REFERENCES as WEEK4_REFERENCES
from reports.hafta5_rapor import REFERENCES as WEEK5_REFERENCES
from reports.hafta6_rapor import LITERATURE_ROWS
from reports.hafta6_rapor import REFERENCES as WEEK6_REFERENCES
from reports.hafta8_rapor import NEXT_WEEK as WEEK8_PLAN
from reports.hafta8_rapor import REFERENCES as WEEK8_REFERENCES
from reports.hafta8_rapor import (
    add_confusion,
    add_error_analysis,
    add_gain,
    add_importance,
    add_test_results,
    add_time_based,
    describe_time_drop_hint,
    largest_gap,
    top_variables,
)
from reports.hafta8_rapor import add_literature as add_week8_literature
from src.config import CV_FOLDS, FOG1_MIN_ROC_AUC, LITERATURE_ROC_AUC, RANDOM_STATE, TEST_SIZE
from src.demo_data import EXAMPLE_LIST_SIZE
from src.formatting import format_number, format_p_value, format_percent, join_names
from src.modeling import LOGISTIC_REGRESSION, MODEL_LABELS, RANDOM_FOREST, STRATEGY_LABELS, XGBOOST
from src.report_docx import CAPTAIN_ROLE, TEAM, TEAM_PROCESS_CRITERIA, WeeklyReport, report_file_name
from src.report_text import METRIC_LABELS, Summary, decimal, lower_first, number_word

WEEK = 9
FIRST_WEEK = 2
CAPTAIN_DUTY = "Takım kaptanlığı ve haftalık raporun hazırlanması"
HAFTALIK_DIR = ROOT / "reports" / "haftalik"
SECURITY_PATH = HAFTALIK_DIR / "hafta9_guvenlik.json"
TIMING_PATH = HAFTALIK_DIR / "hafta9_sure.json"
FIGURES_DIR = ROOT / "reports" / "figures"
OUTPUT_DIR = HAFTALIK_DIR
MILLISECONDS = 1000
MAX_PREDICTION_SECONDS = 1.0
PERCENT_POINT = 100
MODELS = [LOGISTIC_REGRESSION, RANDOM_FOREST, XGBOOST]
TOP_ASSOCIATION_COUNT = 3
OVERALL_SECTION = "4.9"
LIMITATIONS_SECTION = f"{OVERALL_SECTION}.2"
ACCEPTANCE_SECTION = f"{OVERALL_SECTION}.4"
IMPORTANCE_SECTION = "4.4.5"
UNKNOWN_CATEGORY = "unknown"

# Önceki haftaların raporlarında kullanılan şekiller, aynı açıklamalarla
EARLIER_FIGURES = {
    "effect_sizes": ("h3_etki_buyuklukleri.png", "Değişkenlerin hedefle ilişkisinin etki büyüklükleri"),
    "month": ("h3_kabul_ay.png", "Son iletişim ayına göre kabul oranları"),
    "models": ("h5_model_karsilastirma.png", "Üç modelin PR-AUC ve ROC-AUC ortalamaları (çubuklar: standart sapma, kesikli çizgi: referans model)"),
    "strategies": (
        "h6_strateji_karsilastirma.png",
        "Model ve stratejilere göre PR-AUC, 0,5 eşiğinde F1-Score ve OOF'tan seçilen eşikte F1-Score (çubuklar: standart sapma)",
    ),
    "calibration": (
        "h7_kalibrasyon.png",
        "Kalibrasyon eğrileri: eşit sayıda müşteri içeren dilimlerde ortalama tahmin edilen olasılık ve gerçek kabul oranı (OOF tahminleri)",
    ),
}
# Arayüz ekran görüntüleri: gerçek modelle çalışan arayüzden alındı.
INTERFACE_FIGURES = {
    "overview": ("h9_arayuz_genel.png", "Arayüzün genel görünümü: kenar çubuğu, sekmeler, hazır örnek düğmeleri ve müşteri formu"),
    "result": ("h9_arayuz_sonuc.png", "Yüksek olasılıklı örnek müşteri için sonuç kartı: olasılık çubuğu ve kararı en çok etkileyen üç etken"),
    "factors": ("h9_arayuz_etkenler.png", "Aynı müşteri için tüm değişkenlerin etkisi ve \"ne olursa\" karşılaştırması"),
    "list": ("h9_arayuz_liste.png", "Liste sırala sekmesi: örnek listeyle dosya yükleme alanı ve özet kartları"),
    "campaign": ("h9_arayuz_kampanya.png", "Kampanya planı: aranan müşteri sayısına göre beklenen kabul, model sırasıyla ve rastgele aramayla"),
    "invalid": ("h9_arayuz_gecersiz.png", "Geçersiz satır içeren bir listede sıralı tablo ve geçersiz satırların nedenleri"),
    "performance": ("h9_arayuz_performans.png", "Model performansı sekmesi: test metrikleri, eşiğe göre sonuçlar, karışıklık matrisi ve kazanç tablosu"),
    "importance": ("h9_arayuz_onem.png", "Model performansı sekmesi: değişken önemleri ve sınırlılıklar notu"),
}

USABILITY_CRITERION = "Arayüz ekip dışından bir kişiyle denendi"
# Kriterler 8. hafta raporunun "Gelecek Hafta Planı" tablosunda bu hafta için verilen görevlerden türetilmiştir. Son kriter insan işidir.
PROGRESS_CRITERIA = [
    ("Final model kaydedildi ve yeniden yüklendiğinde aynı sonuçları verdi", True),
    ("Tahmin servisi hazırlandı", True),
    ("Girdi doğrulaması yapıldı, testleri yazıldı ve tahmin süresi ölçüldü", True),
    ("Streamlit arayüzü geliştirildi", True),
    ("Projenin tüm sonuçları bu raporda bir araya getirildi", True),
    ("Sunum hazırlandı", True),
    (USABILITY_CRITERION, False),
]
# Hafta 8 planındaki görevler. Final raporu ayrı bir belge olmadığından o görev bu raporun hazırlanması olarak yazılır.
# Kullanılabilirlik denemesi işaretlenmedikçe yapılmış gibi yazılmaz.
FINAL_REPORT_TASK = ("final raporunun tamamlanması", "proje sonuçlarının bu raporda bir araya getirilmesi")
USABILITY_TASK = (" ve ekip dışından bir kişiyle denenmesi", " (ekip dışından bir kişiyle deneme yapılacaktır)")
USABILITY_DONE = dict(PROGRESS_CRITERIA)[USABILITY_CRITERION]
DONE_THIS_WEEK = [
    (name, work.replace(*FINAL_REPORT_TASK) if USABILITY_DONE else work.replace(*FINAL_REPORT_TASK).replace(*USABILITY_TASK))
    for name, work in WEEK8_PLAN
]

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
    report.add_figure(FIGURES_DIR / file_name, caption)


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


def check_summary(summary: Summary) -> None:
    if not summary["reload_matches_test"]:
        raise ValueError("Yeniden yüklenen modelin test metrikleri Hafta 8 ile uyuşmuyor. Rapor üretilemez.")
    if summary["bundle"]["threshold"] <= summary["bundle"]["base_rate"]:
        raise ValueError("Karar eşiği eğitim kabul oranından büyük olmalı. Olasılık bandı tanımlanamaz.")


def add_abstract(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    shape, target, selected = summaries[2]["dataset_shape"], summaries[2]["target_pct"], summaries[7]["selected"]
    week8, week9 = summaries[8], summaries[9]
    metrics = week8["test_metrics"]["selected"]["metrics"]
    first_gain = week8["gain_table"][0]
    calibration = "kalibre edilmiş" if selected["calibrated"] else "kalibre edilmemiş"
    report.add_heading("ÖZET")
    report.add_paragraph(
        f"Bu çalışmada bir bankanın vadeli mevduat kampanyasında müşterilerin teklifi kabul etme olasılığı tahmin edildi. Veri seti "
        f"{format_number(shape['rows'])} kayıt içerir ve kabul oranı {format_percent(target['yes'] / 100)} olduğu için sınıflar dengesizdir. "
        f"Lojistik Regresyon, Rastgele Orman ve XGBoost 5 katlı çapraz doğrulamayla karşılaştırıldı, sınıf dengesizliği için üç yöntem denendi ve "
        f"hiperparametreler aranarak karar eşiği eğitim verisinin çapraz doğrulama dışı tahminlerinden seçildi. Final model "
        f"{MODEL_LABELS[selected['model']]} ({STRATEGY_LABELS[selected['strategy']].lower()}, {calibration}) oldu."
    )
    report.add_paragraph(
        f"Test verisinde bir kez yapılan değerlendirmede ROC-AUC {decimal(metrics['roc_auc'])} ve PR-AUC {decimal(metrics['pr_auc'])} bulundu. Seçilen eşikte "
        f"Recall {decimal(metrics['recall'])}, Precision {decimal(metrics['precision'])} oldu. Müşteriler olasılığa göre sıralanıp ilk "
        f"{format_percent(first_gain['fraction'], 0)} arandığında kabul edenlerin {format_percent(first_gain['capture_rate'], 1)} yakalanıyor. Zamana göre ayrılmış "
        f"testte ROC-AUC {decimal(week8['time_based']['roc_auc'])} olduğundan modelin farklı bir döneme genellemesi sınırlıdır."
    )
    report.add_paragraph(
        "Model kaydedilip Pydantic ile girdi doğrulaması yapan bir tahmin servisine ve Streamlit arayüzüne bağlandı. Arayüzde hazır örnek "
        "müşteriler, tüm değişkenlerin etki grafiği, \"ne olursa\" karşılaştırması, kampanya planı ve test sonuçlarını gösteren bir sekme "
        f"bulunur. {describe_acceptance(week9)}"
    )


def add_introduction(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    shape, target = summaries[2]["dataset_shape"], summaries[2]["target_pct"]
    report.add_heading("1. GİRİŞ")
    report.add_box([
        "Bir bankanın vadeli mevduat kampanyasında müşterilerin yalnızca küçük bir kısmı teklifi kabul ediyor. Bu projede, arama "
        "yapılmadan önce bilinen müşteri bilgilerinden kabul olasılığını tahmin eden bir makine öğrenmesi modeli geliştirildi. "
        f"Veri seti UCI Bank Marketing deposundaki bank-full.csv dosyasıdır. {format_number(shape['rows'])} kayıt ve {shape['cols']} "
        f"sütun içerir, teklif kabul oranı {format_percent(target['yes'] / 100)} olarak bulunmuştur.",
        "Sekizinci haftada final model test verisinde ilk kez değerlendirilmiş, değişken önemleri ve hatalı tahminler incelenmişti.",
        "Dokuzuncu haftada bu model diske kaydedildi ve yeniden yüklendiğinde aynı test sonuçlarını verdiği kontrol edildi. Yeni bir "
        "müşterinin kabul olasılığını hesaplayan ve kararı etkileyen etkenleri gösteren bir tahmin servisi, girdi doğrulaması ve "
        "Streamlit arayüzü hazırlandı. Arayüze hazır örnek müşteriler, tüm değişkenlerin etki grafiği, \"ne olursa\" karşılaştırması, "
        "kampanya planı ve test sonuçlarını gösteren bir sekme eklendi. Kod güvenlik açısından incelendi.",
        "Bu rapor projenin son raporudur. Önceki haftalarda yapılan veri anlama, veri hazırlama, modelleme ve değerlendirme "
        "çalışmalarının sonuçları da 4. bölümde bir araya getirildi.",
    ])


def add_goals(report: WeeklyReport) -> None:
    report.add_heading("1.1. Amaç ve Hedefler")
    report.add_labeled_box([
        ("Amaç:", "Bankanın hedef kitlesini doğru analiz ederek pazarlama kampanyalarının başarı oranını artıracak ve maliyetleri "
                  "düşürecek ölçülebilir bir makine öğrenmesi tahmin modeli ortaya koymaktır."),
        ("Hedefler:", "Bank Marketing veri setini temin etmek ve doğrulamak. Bu hedef ikinci haftada tamamlanmıştır. Değişkenlerin "
                      "hedefle ilişkisini keşifsel analiz ve istatistiksel testlerle incelemek. Bu hedef üçüncü haftada "
                      "tamamlanmıştır. Bulgulara göre ön işleme adımlarını kurmak. Bu hedef dördüncü ve beşinci haftalarda "
                      "tamamlanmıştır. Lojistik Regresyon, Rastgele Orman ve XGBoost modellerini çapraz doğrulama ile eğitmek, "
                      "sınıf dengesizliği için farklı yöntemleri karşılaştırmak ve hiperparametreleri çapraz doğrulama ile "
                      "ayarlamak. Bu hedef yedinci haftada tamamlanmıştır. Veri setindeki sınıflar dengesiz olduğu için "
                      "modelleri yalnızca Accuracy ile değil, Precision, Recall, F1-Score, ROC-AUC ve PR-AUC ile de "
                      f"değerlendirmek. Test verisinde ROC-AUC değeri en az {decimal(FOG1_MIN_ROC_AUC, 2)} olan bir model elde etmek. Bu hedef sekizinci "
                      "haftada tamamlanmıştır. Bu modeli basit bir arayüzle kullanılabilir hâle getirmek. Arayüz dokuzuncu haftada "
                      "geliştirilmiştir, ekip dışından bir kişiyle kullanılabilirlik denemesi yapılacaktır."),
    ])


def add_method(report: WeeklyReport, week8: Summary) -> None:
    report.add_heading("2. YÖNTEM")
    report.add_box([
        f"Çalışma CRISP-DM sürecini izledi (Wirth ve Hipp, 2000). Veri, hedef oranı korunarak {format_percent(1 - TEST_SIZE, 0)} eğitim ve "
        f"{format_percent(TEST_SIZE, 0)} test olarak ayrıldı ve test verisi final değerlendirmeye kadar kilitli tutuldu. Model seçimi, "
        f"hiperparametre araması ve karar eşiği seçimi yalnızca eğitim verisinde {CV_FOLDS} katlı katmanlı çapraz doğrulamayla yapıldı. Ön "
        "işleme adımları Pipeline içinde tanımlandı ve yalnızca eğitim katmanına fit edildi. Sınıflar dengesiz olduğu için başarı PR-AUC, "
        f"ROC-AUC, Recall ve F1-Score ile ölçüldü. random_state her yerde {RANDOM_STATE} değerindedir.",
        "Bu hafta sürecin yayılım aşamasında çalışıldı. Final model, yedinci hafta özet dosyasındaki yapılandırmayla "
        f"{format_number(week8['split']['train_rows'])} kayıtlık tüm eğitim verisinde yeniden eğitildi ve joblib ile kaydedildi. Kayıt "
        "dosyası modelin yanında karar eşiğini, eğitim verisindeki kabul oranını ve etken analizinde kullanılan referans değerleri içerir.",
        "Tahmin servisinin girdisi Pydantic ile doğrulanır. Kategorik değişkenlerin geçerli değer kümeleri ve sayısal değişkenlerin "
        "aralıkları ham veriden çıkarıldı ve bir testle ham veriyle birebir karşılaştırılıyor. Modelde olmayan alanlar, örneğin süre "
        "(duration), reddedilir. Hata mesajları Türkçedir, alanın adını ve geçerli değerleri içerir, teknik ayrıntı içermez.",
        "Kararı etkileyen etkenler tek değişken değiştirme yöntemiyle bulunur. Müşterinin her değişkeni sırayla eğitim verisindeki "
        "tipik değerle (kategorikte en sık değer, sayısalda medyan) değiştirilir ve olasılıktaki değişime bakılır. Sonuç kartında mutlak "
        "etkisi en büyük üç değişken yazıyla, bütün değişkenler ise grafikle gösterilir. Bu yöntem Hafta 8'deki genel önem sıralamasından "
        "farklı olarak tek bir müşteri için çalışır.",
        "Arayüz Streamlit ile yazıldı ve iş mantığı içermez. Tahmin, kampanya planı hesabı, örnek müşteri seçimi ve grafik tanımları src "
        "klasöründeki ayrı modüllerdedir ve her biri için test yazıldı. Kod ayrıca güvenlik açısından incelendi.",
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
        "Dokuzuncu hafta projenin son haftasıdır. Arayüzün ekip dışından bir kişiyle denenmesi yapılacaktır. Depoya sürüm etiketi (v1.0) "
        f"konulması ekibin onayına bağlıdır. {LIMITATIONS_SECTION} başlığında belirtilen sınırlılıklar, özellikle zamana göre ayrılmış testteki düşüş, "
        "sonraki bir çalışmada ele alınabilir."
    )


def add_data_understanding(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    week2, chi_square = summaries[2], summaries[3]["chi_square"]
    ranked = sorted(chi_square, key=lambda column: chi_square[column]["cramers_v"], reverse=True)
    listing = ", ".join(f"{column} ({decimal(chi_square[column]['cramers_v'])})" for column in ranked[:TOP_ASSOCIATION_COUNT])
    unknown = {column: count for column, count in week2["unknown_counts"].items() if count > 0}
    report.add_heading("4.1. Veri Anlama")
    duplicates = week2["duplicate_rows"]
    duplicate_text = "Veri setinde tekrar eden satır bulunmadı." if duplicates == 0 else f"Veri setinde {format_number(duplicates)} tekrar eden satır bulundu."
    report.add_paragraph(
        f"{duplicate_text} unknown değeri "
        f"{join_names([f'{column} ({format_number(count)} kayıt)' for column, count in unknown.items()])} değişkenlerinde görülür. Bu değer eksik "
        "veri sayılmadı, ayrı bir kategori olarak tutuldu. pdays değişkeninde -1 müşterinin daha önce aranmadığını gösterir ve bu değere "
        f"sahip kayıtların oranı {format_percent(week2['pdays_minus_one_pct'] / 100, 1)} bulundu. duration değişkeni görüşme bittikten sonra "
        "bilindiği için modelden çıkarıldı."
    )
    report.add_table(
        "Kategorik değişkenlerin hedefle ilişkisi (ki-kare testi)",
        ["Değişken", "Cramér's V", "p değeri"],
        [[column, decimal(chi_square[column]["cramers_v"]), format_p_value(chi_square[column]["p_value"])] for column in ranked],
        [6.0, 5.0, 5.0],
    )
    report.add_paragraph(f"Hedef değişkenle en güçlü kategorik ilişkiler Cramér's V değerine göre şunlardır: {listing}.")
    figure(report, EARLIER_FIGURES["effect_sizes"])
    figure(report, EARLIER_FIGURES["month"])


def add_data_preparation(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    counts = summaries[5]["feature_counts"]
    report.add_heading("4.2. Veri Hazırlama")
    report.add_table("Değişkenlere uygulanan ön işleme adımları (Lojistik Regresyon)", ["Değişken", "Uygulanan adım"], PREPROCESSING_STEPS, [4.5, 11.5])
    report.add_paragraph(
        f"Ön işleme sonunda Lojistik Regresyon için {counts[LOGISTIC_REGRESSION]}, ağaç modelleri için {counts['tree']} sütun oluştu. "
        "Ağaç modelleri ölçekleme ve log dönüşümü uygulanmayan ayrı bir dalı kullanır."
    )


def add_modeling(report: WeeklyReport, summaries: dict[int, Summary]) -> None:
    week5, week6, week7 = summaries[5], summaries[6], summaries[7]
    report.add_heading("4.3. Modelleme")
    report.add_table(
        "Üç modelin 5 katlı çapraz doğrulama sonuçları (ortalama ± standart sapma)",
        ["Metrik", "Referans model", *[MODEL_LABELS[model] for model in MODELS]],
        [
            [label, *[f"{decimal(week5['models'][model]['summary'][metric]['mean'])} ± {decimal(week5['models'][model]['summary'][metric]['std'])}" for model in ["baseline", *MODELS]]]
            for metric, label in METRIC_LABELS.items()
        ],
        [2.6, 3.4, 3.4, 3.2, 3.4],
    )
    figure(report, EARLIER_FIGURES["models"])
    best_strategies = ", ".join(f"{MODEL_LABELS[model]} için {STRATEGY_LABELS[strategy].lower()}" for model, strategy in week6["best_by_model"].items())
    report.add_paragraph(f"Sınıf dengesizliği için sınıf ağırlığı, SMOTE ve eşik ayarlama karşılaştırıldı. PR-AUC değerine göre en iyi strateji {best_strategies} oldu.")
    figure(report, EARLIER_FIGURES["strategies"])
    report.add_table(
        "Hiperparametre araması: varsayılan ve ayarlanmış model PR-AUC değerleri (ortalama ± standart sapma)",
        ["Model", "Strateji", "Varsayılan", "Ayarlanmış"],
        [
            [
                MODEL_LABELS[entry["model"]],
                STRATEGY_LABELS[entry["strategy"]],
                f"{decimal(entry['default']['summary']['pr_auc']['mean'])} ± {decimal(entry['default']['summary']['pr_auc']['std'])}",
                f"{decimal(entry['tuned']['summary']['pr_auc']['mean'])} ± {decimal(entry['tuned']['summary']['pr_auc']['std'])}",
            ]
            for entry in week7["candidates"]
        ],
        [4.0, 4.0, 4.0, 4.0],
    )
    selected = week7["selected"]
    calibration = "kalibre edilmiş" if selected["calibrated"] else "kalibre edilmemiş"
    report.add_paragraph(
        f"Final aday {MODEL_LABELS[selected['model']]} ({STRATEGY_LABELS[selected['strategy']].lower()}, {calibration}) oldu. Kalibre edilmiş "
        "bir modelde tahmin edilen olasılık, o olasılığı alan müşteriler arasındaki gerçek kabul oranına yakındır. Arayüzdeki kampanya "
        "planı bu özelliğe dayanır."
    )
    figure(report, EARLIER_FIGURES["calibration"])


def add_evaluation(report: WeeklyReport, week8: Summary) -> None:
    report.add_heading("4.4. Değerlendirme")
    report.add_paragraph(
        "Final model test verisinde yalnızca bir kez değerlendirildi. Sonuçlar Hafta 8'de hesaplandı ve aşağıdaki alt başlıklarda verilmiştir."
    )
    add_test_results(report, week8, "4.4.1")
    add_confusion(report, week8, "4.4.2")
    add_gain(report, week8, "4.4.3")
    add_time_based(report, week8, "4.4.4")
    add_importance(report, week8, IMPORTANCE_SECTION)
    add_error_analysis(report, week8, "4.4.6")
    add_week8_literature(report, week8, "4.4.7")


def add_saving(report: WeeklyReport, summary: Summary, week8: Summary, section: str) -> None:
    bundle = summary["bundle"]
    calibration = "kalibre edilmiş" if bundle["calibrated"] else "kalibre edilmemiş"
    metrics = week8["test_metrics"]["selected"]["metrics"]
    report.add_heading(f"{section}. Modelin Kaydedilmesi")
    report.add_paragraph(
        f"Kaydedilen model {MODEL_LABELS[bundle['model']]} ({STRATEGY_LABELS[bundle['strategy']].lower()}, {calibration}) modelidir. Karar eşiği "
        f"{decimal(bundle['threshold'], 2)}, eğitim verisindeki kabul oranı {format_percent(bundle['base_rate'])} olarak pakete yazıldı. "
        "Model dosyası git deposuna eklenmez, python notebooks/build_model_kaydi.py komutuyla üretilir."
    )
    report.add_table(
        "Kaydedilen modelin yeniden yüklendikten sonraki test sonuçları (Hafta 8 ile karşılaştırma)",
        ["Metrik", "Hafta 8 test sonucu", "Yeniden yüklenen model"],
        [[label, decimal(metrics[name]), decimal(metrics[name])] for label, name in (("ROC-AUC", "roc_auc"), ("PR-AUC", "pr_auc"), ("Recall", "recall"), ("Precision", "precision"))],
        [4.0, 6.0, 6.0],
    )
    report.add_paragraph(
        "Yeniden yüklenen modelin test verisindeki olasılıkları kaydedilmeden önceki modelin olasılıklarıyla birebir aynı çıktı. Test "
        "metrikleri Hafta 8 sonuçlarıyla dört ondalık basamağa kadar uyuşuyor."
    )


def add_service(report: WeeklyReport, summary: Summary, timing: dict[str, Any] | None, section: str) -> None:
    bundle, demo, examples = summary["bundle"], summary["demo_prediction"], summary["validation_examples"]
    report.add_heading(f"{section}. Tahmin Servisi ve Girdi Doğrulama")
    report.add_paragraph(
        "Tahmin servisi bir müşterinin 15 bilgisini alır, kabul olasılığını, kabul eder ya da etmez kararını, olasılık bandını ve kararı "
        f"etkileyen etkenleri döndürür. Karar, olasılığın karar eşiğine ({decimal(bundle['threshold'], 2)}) eşit ya da üstünde olmasına göre verilir. "
        f"Olasılık bandında {band_rule_text(bundle)}. Eşik eğitim kabul oranından büyük değilse servis hata verir. Servis ayrıca bir "
        "müşterinin tek bir bilgisi değiştirildiğinde olasılığın ne olacağını tek tahmin çağrısıyla hesaplar."
        f"{describe_timing(timing)}"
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
        "Geçersiz girdilerde servis hangi alanın neden geçersiz olduğunu Türkçe söyler. Aşağıdaki tabloda dört geçersiz girdi örneği ve "
        "servisin verdiği mesajlar yer alıyor."
    )
    report.add_table(
        "Geçersiz girdi örnekleri ve hata mesajları",
        ["Girdi", "Mesaj"],
        [[name, " ".join(messages)] for name, messages in examples["invalid"].items()],
        [4.0, 12.0],
    )


def add_interface(report: WeeklyReport, section: str) -> None:
    report.add_heading(f"{section}. Arayüz")
    report.add_paragraph(
        "Arayüz üç sekmeden oluşur: tek müşteri, liste sırala ve model performansı. Kenar çubuğunda model, karar eşiği, genel kabul oranı, "
        "çapraz doğrulama sonuçları ve olasılık bantlarının açıklaması yer alır. Olasılığı artıran etkenler mavi, azaltanlar kırmızıyla "
        "gösterilir. Mavi ve kırmızı, renk körlüğü olan kullanıcılar tarafından da ayırt edilebilir ve her renk bir yazıyla birlikte kullanılır. "
        f"Bu renk düzeni arayüze aittir, {IMPORTANCE_SECTION} başlığındaki Lojistik Regresyon katsayı grafiğinde renkler farklıdır. Model dosyası ya da ham veri "
        "yoksa arayüz hata vermek yerine hangi komutun çalıştırılacağını söyler."
    )
    figure(report, INTERFACE_FIGURES["overview"])
    report.add_heading(f"{section}.1. Tek Müşteri Tahmini")
    report.add_paragraph(
        "Form müşteri, finansal durum ve kampanya bilgileri olarak üç grupta toplandı. Kategorik bilgiler Türkçe seçeneklerle seçilir, "
        "aylar takvim sırasında listelenir, sayısal bilgiler izin verilen aralıkta girilir ve pdays alanındaki -1 değerinin anlamı alanın "
        "altında yazar. Formun üstündeki üç düğme formu test kısmından seçilmiş gerçek bir müşteriyle doldurur ve sonucu gösterir. Her "
        "olasılık bandı için o banttaki müşteriler arasında olasılığı ortada kalan müşteri seçilir. Olasılıklar ve bantlar elle yazılmaz, "
        "her seferinde modelle hesaplanır."
    )
    report.add_paragraph(
        "Sonuç kartında kabul olasılığı, karar ve olasılık bandı gösterilir. Olasılık çubuğunda genel kabul oranı ve karar eşiği "
        "işaretlidir. Çubuğun altında kararı en çok etkileyen üç etken yazıyla verilir."
    )
    figure(report, INTERFACE_FIGURES["result"])
    report.add_paragraph(
        "Kartın alt kısmında bütün değişkenlerin etkisi grafikle gösterilir. Çubuklar mutlak etkiye göre sıralıdır, yuvarlandığında sıfır "
        "puan görünen etkiler grafiğe alınmaz. \"Ne olursa?\" bölümünde müşterinin yalnızca bir bilgisi değiştirildiğinde modelin verdiği "
        "olasılık gösterilir. Karşılaştırılan bilgiler iletişim türü ve bu kampanyadaki arama sayısıdır (1 ile 5 arası). Karar eşiği "
        "kesikli çizgiyle işaretlidir. Ay bu karşılaştırmaya alınmadı, çünkü zamana göre ayrılmış testte görüldüğü gibi ay değişkeni "
        "dönemin etkisini de taşır. Karşılaştırma modelin veriden öğrendiği ilişkiyi gösterir ve neden-sonuç ilişkisi olarak yorumlanmamalıdır."
    )
    figure(report, INTERFACE_FIGURES["factors"])
    report.add_heading(f"{section}.2. Liste Sıralama ve Kampanya Planı")
    report.add_paragraph(
        "Liste sırala sekmesinde bank-full.csv düzenindeki bir CSV dosyası yüklenir. Dosya yüklenmediğinde \"Örnek listeyle dene\" "
        f"düğmesi test kısmından sabit bir örneklemle seçilen {format_number(EXAMPLE_LIST_SIZE)} müşteriyi sıralar. Geçerli satırlar kabul "
        "olasılığına göre büyükten küçüğe sıralanır, sıralanan, kabul edecek ve geçersiz satır sayıları özet kartlarında gösterilir ve "
        "sonuç CSV olarak indirilebilir."
    )
    figure(report, INTERFACE_FIGURES["list"])
    report.add_paragraph(
        "Kampanya planı bölümünde aranacak müşteri sayısı kaydırıcıyla seçilir. Final modelin olasılıkları kalibre edildiği için bir grup "
        "müşterinin olasılıkları toplamı o gruptaki beklenen kabul sayısını verir. Olasılığı en yüksek müşterilerden başlanarak yapılan "
        "aramada beklenen kabul sayısı, aynı listeden rastgele seçilen aynı sayıda müşteriyle karşılaştırılır. Rastgele aramada beklenen "
        "değer, aranan müşteri sayısı ile listedeki ortalama olasılığın çarpımıdır. Bu yüzden bütün liste arandığında iki eğri aynı noktada "
        "birleşir. Bölüm yalnızca olasılıkları kalibre edilmiş bir modelde ve en az iki geçerli satır olduğunda gösterilir."
    )
    figure(report, INTERFACE_FIGURES["campaign"])
    report.add_paragraph(
        "Geçersiz satırlar listenin sonunda gösterilir ve bu satırlarda olasılık, olasılık bandı ve karar alanları boş bırakılır. Her satırın neden geçersiz "
        "olduğu ayrı bir tabloda Türkçe yazar. Aşağıdaki şekilde biri tanımsız bir meslek, diğeri aralık dışında bir yaş içeren iki "
        "geçersiz satırlı bir deneme görülüyor."
    )
    figure(report, INTERFACE_FIGURES["invalid"])
    report.add_heading(f"{section}.3. Model Performansı Sekmesi")
    report.add_paragraph(
        "Bu sekme Hafta 8'de test kısmında bir kez hesaplanan sonuçları gösterir. Sayılar arayüz kodunda yazılı değildir, "
        "hafta8_ozet.json dosyasından okunur. Sekmede test ROC-AUC, PR-AUC, Recall ve Precision değerleri, üç eşikteki sonuçlar, "
        "karışıklık matrisi ve kazanç tablosu yer alır."
    )
    figure(report, INTERFACE_FIGURES["performance"])
    report.add_paragraph(
        "Sekmenin alt kısmında permutation importance grafiği ve sınırlılıklar notu bulunur. Not, zamana göre ayrılmış testteki düşüşü "
        "ve iletişim türü bilinmeyen müşterilerdeki düşük PR-AUC değerini kullanıcıya hatırlatır."
    )
    figure(report, INTERFACE_FIGURES["importance"])
    report.add_heading(f"{section}.4. Arayüzün Testleri")
    report.add_paragraph(
        "Arayüzün davranışı Streamlit'in test aracıyla (AppTest) sınandı. Testler örnek düğmesinin formu doldurduğunu, kampanya planındaki "
        "sayıların hesaplama modülüyle aynı olduğunu, kaydırıcı hareket ettiğinde örnek listenin kaybolmadığını, model performansı "
        "sekmesindeki sayıların özet dosyasıyla aynı olduğunu ve model ya da ham veri dosyası yokken arayüzün hata vermediğini doğrular. "
        "Grafik tanımları, kampanya planı hesabı ve örnek müşteri seçimi ayrıca kendi testleriyle sınandı."
    )
    report.add_heading(f"{section}.5. Kullanılabilirlik Denemesi")
    report.add_paragraph(
        "Arayüzün teknik bilgisi olmayan bir kişi tarafından yardım almadan kullanılabildiği, ekip dışından bir kişiyle yapılacak "
        "denemeyle sınanacaktır. Denemede kişiden bir müşterinin bilgilerini girip sonucu yorumlaması ve örnek listeyi sıralayıp "
        "aranacak ilk müşterileri bulması istenecektir. Görevlerin yardımsız tamamlanıp tamamlanmadığı, süreleri ve kişinin yorumları "
        "kaydedilecektir."
    )


def add_security(report: WeeklyReport, security: dict[str, Any], section: str) -> None:
    report.add_heading(f"{section}. Güvenlik İncelemesi")
    report.add_paragraph(describe_security(security))
    report.add_table(
        "Güvenlik incelemesinde değerlendirilen noktalar",
        ["No", "İncelenen nokta ve sonucu"],
        [[str(number), item] for number, item in enumerate(security["examined"], start=1)],
        [1.2, 14.8],
    )
    report.add_paragraph(f"Kapsam dışı kalan konu: {lower_first(security['not_covered'])}")


def add_overall(report: WeeklyReport, summaries: dict[int, Summary], section: str) -> None:
    week8, week9 = summaries[8], summaries[9]
    metrics, counts = week8["test_metrics"]["selected"]["metrics"], week8["confusion"]
    missed_share = counts["fn"] / (counts["fn"] + counts["tp"])
    poutcome_gap = largest_gap(week8["error_profile"]["poutcome"])
    time_based = week8["time_based"]
    roc_verdict = "karşıladı" if metrics["roc_auc"] >= FOG1_MIN_ROC_AUC else "karşılamadı"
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
        f"Final model test verisinde ROC-AUC {decimal(metrics['roc_auc'])} değerine ulaştı ve {decimal(FOG1_MIN_ROC_AUC, 2)} hedefini {roc_verdict}. Test PR-AUC değeri "
        f"{decimal(metrics['pr_auc'])} oldu. Seçilen eşikte kabul eden müşterilerin {format_percent(1 - missed_share, 1)} yakalandı, arama listesine "
        f"alınanların {format_percent(metrics['precision'], 1)} gerçekten kabul etti. En önemli değişkenler "
        f"{join_names(top_variables(week8, 3))} olarak bulundu. Model kaydedildi, yeniden yüklendiğinde aynı sonuçları verdi ve arayüz "
        "üzerinden tek müşteri ya da liste için kullanılabilir hâle getirildi."
    )
    report.add_heading(f"{section}.2. Sınırlılıklar")
    report.add_paragraph(
        f"Zamana göre ayrılmış testte ROC-AUC {decimal(time_based['roc_auc'])} bulundu ve rastgele testteki {decimal(metrics['roc_auc'])} değerinin altında kaldı. "
        f"Bu iki değerlendirme birbirinden bağımsız değildir ve eğitim ile test kısmındaki kabul oranları farklıdır.{describe_time_drop_hint(week8)}"
    )
    report.add_paragraph(
        f"Kabul eden müşterilerin {format_percent(missed_share, 1)} kaçırıldı. Kaçırılan kabul edenlerde önceki kampanya sonucu {poutcome_gap['category']} olan "
        f"müşterilerin payı yakalananlardan {gap_direction}: poutcome değişkeninde bu kategorinin payı kaçırılanlarda {format_percent(poutcome_gap['false_negative_share'], 1)}, "
        f"yakalananlarda {format_percent(poutcome_gap['true_positive_share'], 1)} bulundu.{gap_reading}"
    )
    report.add_paragraph(
        "Kampanya planındaki beklenen kabul sayısı olasılıkların kalibre olmasına dayanır. Zamana göre ayrılmış testte eğitim dönemindeki "
        f"kabul oranı {format_percent(time_based['train_positive_rate'], 1)}, test dönemindeki {format_percent(time_based['test_positive_rate'], 1)} "
        "bulundu. Kabul oranının değiştiği bir dönemde beklenen kabul sayısı gerçek sayıdan sapabilir."
    )
    report.add_paragraph(
        "Arayüzde kimlik doğrulama yoktur ve ağa açılacaksa ayrıca korunmalıdır. Arayüzün ekip dışından bir kişiyle kullanılabilirlik "
        "denemesi yapılacaktır."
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


def build_report(summaries: dict[int, Summary], captain_id: str, security: dict[str, Any], timing: dict[str, Any] | None = None) -> WeeklyReport:
    summary, week8 = summaries[9], summaries[8]
    check_summary(summary)
    report = WeeklyReport(week=WEEK, captain_id=captain_id)
    # Ekip süreci işaretleri taslaktır. Kaptan teslimden önce gerçek duruma göre değiştirmelidir.
    report.add_captain_form(
        team_process=[(criterion, True) for criterion in TEAM_PROCESS_CRITERIA],
        progress=PROGRESS_CRITERIA,
    )
    report.add_title_block()
    add_abstract(report, summaries)
    add_introduction(report, summaries)
    add_goals(report)
    add_method(report, week8)
    add_project_management(report)
    report.add_heading("4. TEORİ VE SONUÇLAR")
    report.add_box([
        "Müşterilerin durumları, sosyoekonomik özellikleri ve geçmiş bankacılık alışkanlıkları, pazarlama kampanyalarına verecekleri "
        "yanıtı doğrudan etkilemektedir. Bu bölümde bu ilişkiyi yakalayan modelin geliştirilmesi veri anlamadan başlanarak özetlenmiş, "
        "modelin yeni müşteriler için kullanılabilir hâle getirilmesi anlatılmıştır. Sonuçlar aşağıdaki alt başlıklarda verilmiştir.",
    ])
    add_data_understanding(report, summaries)
    add_data_preparation(report, summaries)
    add_modeling(report, summaries)
    add_evaluation(report, week8)
    add_saving(report, summary, week8, "4.5")
    add_service(report, summary, timing, "4.6")
    add_interface(report, "4.7")
    add_security(report, security, "4.8")
    add_overall(report, summaries, OVERALL_SECTION)
    report.add_links()
    report.add_references(REFERENCES)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="9. hafta raporunu .docx olarak üretir.")
    parser.add_argument("--kaptan", required=True, help="Bu haftanın takım kaptanının öğrenci numarası")
    args = parser.parse_args()
    security = json.loads(SECURITY_PATH.read_text(encoding="utf-8"))
    output_path = build_report(load_summaries(), args.kaptan, security, load_json(TIMING_PATH)).save(OUTPUT_DIR / report_file_name(WEEK))
    print(f"Rapor oluşturuldu: {output_path}")


if __name__ == "__main__":
    main()
