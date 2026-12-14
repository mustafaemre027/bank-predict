"""Mevcut bank-predict projesi için salt okunur yerel BankTech arayüzü."""

from __future__ import annotations

import json
import threading
from datetime import datetime
import math
import sys
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import lru_cache
from urllib.parse import urlsplit

model_lock = threading.Lock()
HERE = Path(__file__).resolve().parent
roots = [HERE, *HERE.parents, Path.cwd()]
ROOT = next((r for r in roots if (r / "src/predict_service.py").is_file()), None)
if ROOT is None:
    raise SystemExit("BankTech klasörünü bank-predict projesinin içine yerleştirin.")
if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))

import pandas as pd
from pydantic import ValidationError
from src import model_store, demo_data
from src.config import FEATURE_COLUMNS
from src.predict_service import predict_customer, predict_batch, what_if
from src.schemas import CustomerInput

FILES = {
    "index.html": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
    "400Regular.woff": "font/woff",
    "700Bold.woff": "font/woff",
    "OFL.txt": "text/plain; charset=utf-8",
}


def single(row):
    r = predict_customer(row, bundle)

    def vary(key, values):
        return [float(p) for _, p in what_if(row, bundle, key, values)]

    return dict(
        p=float(r.probability),
        threshold=float(bundle.threshold),
        base=float(bundle.base_rate),
        f=[[f.feature, float(f.effect)] for f in r.factors],
        c=vary("contact", ["cellular", "telephone", "unknown"]),
        a=vary("campaign", [1, 2, 3, 4, 5]),
    )


def score(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 2000:
        raise ValueError("Tek işlemde 1–2000 satır bekleniyor.")
    # Geçersiz satırları giriş sırasına geri yerleştir. Sıralama tüm CSV işlendikten sonra yapılır.
    records = []
    results = []
    indices = []
    for i, row in enumerate(rows):
        try:
            validated = CustomerInput.model_validate(row).model_dump()
        except ValidationError:
            results.append({"error": "Müşteri alanları uyumsuz veya eksik."})
            continue
        results.append({})
        indices.append(i)
        records.append(validated)
    if records:
        ranked = predict_batch(pd.DataFrame(records, columns=FEATURE_COLUMNS), bundle)
        for position, value in ranked["probability"].items():
            results[indices[position]] = (
                {"p": float(value)} if math.isfinite(float(value)) else {"error": "Olasılık hesaplanamadı."}
            )
    return results


@lru_cache(maxsize=1)
def examples():
    customers = demo_data.load_test_customers()
    frame = customers[FEATURE_COLUMNS].sample(n=min(2000, len(customers)), random_state=42)
    return frame.to_dict(orient="records")


@lru_cache(maxsize=1)
def sample():
    rows = examples()[:200]
    return [dict(id=i, row=r, **v) for i, (r, v) in enumerate(zip(rows, score(rows)), 1)]


def profile(num):
    scores = sample()

    def match(data):
        return [
            x
            for x in data
            if "p" in x and int(x["p"] >= bundle.base_rate) + int(x["p"] >= bundle.threshold) == num
        ]

    candidates = match(scores)
    if not candidates and len(examples()) > 200:
        rest = examples()[200:]
        candidates = match([dict(row=r, **v) for r, v in zip(rest, score(rest))])
    if not candidates:
        raise ValueError("Bu bantta örnek bulunamadı. Başka bir profil seçin.")
    return sorted(candidates, key=lambda x: x["p"])[len(candidates) // 2]["row"]


class InputProblem(Exception):
    pass


def algorithm(value):
    k = str(value).lower()
    if "xgb" in k:
        return "XGBoost"
    if "forest" in k or k == "rf":
        return "Rastgele Orman"
    if "logistic" in k or k in ("lr", "logreg"):
        return "Lojistik Regresyon"
    return str(value)


def report_data():
    folder = ROOT / "reports" / "haftalik"
    summary = folder / "hafta8_ozet.json"
    if not summary.exists():
        raise InputProblem("Performans için reports/haftalik/hafta8_ozet.json dosyası gerekiyor.")
    d = json.loads(summary.read_text(encoding="utf-8-sig"))
    test = d["test_metrics"]
    selected = test["selected"]
    mt = selected["metrics"]
    matrix = selected["confusion"]
    trained = getattr(bundle, "metadata", {}).get("selected", {})
    if trained and any(
        trained.get(k) != d["selected"].get(k) for k in ("params", "strategy", "model", "calibrated")
    ):
        raise InputProblem(
            "Bu rapor ve model farklı ayarlara ait. Lütfen aynı çalışmanın raporunu ve modelini kullanın."
        )
    if abs(float(selected["threshold"]) - float(bundle.threshold)) > 0.0001:
        raise InputProblem("Model ile final raporunun eşikleri farklı. Aynı çalışmanın dosyalarını kullanın.")

    def threshold_data(key):
        row = test[key]
        return [
            row["threshold"],
            *[row["metrics"][k] for k in ("precision", "recall", "f1", "accuracy")],
            row["predicted_positive_share"],
        ]

    comp = []
    week5 = folder / "hafta5_ozet.json"
    if week5.exists():
        try:
            from src.modeling import LOGISTIC_REGRESSION, RANDOM_FOREST, XGBOOST

            models = json.loads(week5.read_text(encoding="utf-8-sig"))["models"]
            for key, title in zip(
                (LOGISTIC_REGRESSION, RANDOM_FOREST, XGBOOST),
                ("Lojistik Regresyon", "Rastgele Orman", "XGBoost"),
            ):
                series = models[key]["summary"]
                comp.append(
                    [title, *[series[m]["mean"] for m in ("pr_auc", "roc_auc", "recall", "precision", "f1")]]
                )
        except (KeyError, ValueError, TypeError, ImportError):
            comp = []
    unknown = next(
        ([r["pr_auc"], r["positive_rate"]] for r in d["group_metrics"]["contact"] if r["group"] == "unknown"),
        None,
    )

    def stamp(f):
        return datetime.fromtimestamp(f.stat().st_mtime).strftime("%d.%m.%Y %H:%M")

    return {
        "name": algorithm(d["selected"].get("model", getattr(bundle, "metadata", {}).get("model", ""))),
        "total": (d["split"]["test_rows"] + d["split"]["train_rows"]) if "train_rows" in d["split"] else None,
        "curves": (ROOT / "reports/figures/h8_test_pr_roc.png").is_file(),
        "gainfigure": (ROOT / "reports/figures/h8_kazanc.png").is_file(),
        "n": d["split"]["test_rows"],
        "roc": mt["roc_auc"],
        "pr": mt["pr_auc"],
        "matrix": [matrix[k] for k in ("tn", "fp", "fn", "tp")],
        "thresholds": [threshold_data(k) for k in ("selected", "default_0_5", "target_recall")],
        "comparisons": comp,
        "unknown": unknown,
        "timeTest": [
            d["time_based"][k] for k in ("roc_auc", "pr_auc", "train_positive_rate", "test_positive_rate")
        ],
        "features": [[row["feature"], row["importance_mean"]] for row in d["permutation_importance"]],
        "gains": [
            [r[k] for k in ("fraction", "contacted", "captured_positives", "capture_rate", "lift")]
            for r in d["gain_table"]
        ],
        "version": stamp(ROOT / "models/final_model.joblib"),
        "time": "8. hafta raporu · " + stamp(summary),
        "reason": d["selected"].get("reason"),
        "calibrated": bool(d["selected"].get("calibrated", False)),
    }


def dispatch(route, data):
    if route == "/api/report":
        return report_data()
    if route == "/api/session":
        return dict(
            threshold=float(bundle.threshold),
            base=float(bundle.base_rate),
            name=algorithm(getattr(bundle, "metadata", {}).get("model", "Model")),
            calibrated=bool(getattr(bundle, "metadata", {}).get("calibrated", False)),
        )
    if route == "/api/predict":
        return single(data)
    if route == "/api/batch":
        return score(data)
    if route == "/api/profile":
        return profile(int(data["index"]))
    if route == "/api/sample":
        return sample()
    raise ValueError("Bilinmeyen işlem.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_bytes(self, content, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        name = urlsplit(self.path).path.lstrip("/") or "index.html"
        if self.headers.get("Host") == host and name in ("h8_test_pr_roc.png", "h8_kazanc.png"):
            plot = ROOT / "reports/figures" / name
            if plot.is_file():
                self.send_bytes(plot.read_bytes(), "image/png")
                return
        if self.headers.get("Host") != host or name not in FILES:
            self.send_error(404)
            return
        body = (HERE / "ui" / name).read_bytes()
        self.send_bytes(body, FILES[name])

    def do_POST(self):
        if (
            self.headers.get("Host") != host
            or self.headers.get("Origin") != url
            or self.headers.get("X-BankTech") != "1"
            or self.headers.get_content_type() != "application/json"
        ):
            self.send_error(403)
            return
        mime = "application/json; charset=utf-8"
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 4_000_000:
                raise ValueError("İstek boyutu geçersiz.")
            obj = json.loads(self.rfile.read(length))
            with model_lock:
                response = json.dumps(dispatch(self.path, obj), allow_nan=False).encode()
        except Exception as err:
            print("İşlem tamamlanamadı:", type(err).__name__, self.path[:40])
            detail = (
                "Rapor alanlarını ve projenin sürümünü kontrol edin."
                if self.path == "/api/report"
                else "Bilgileri ve proje sürümünü kontrol edin."
            )
            if isinstance(err, InputProblem):
                detail = str(err)
            elif isinstance(err, ValidationError):
                detail = "Alanları kontrol edin — " + ", ".join(
                    str(e["loc"][-1]) if e["loc"] else "kampanya geçmişi" for e in err.errors()
                )
            elif isinstance(err, FileNotFoundError):
                detail = "Örnekler için data/raw/bank-full.csv dosyasını kontrol edin."
            elif type(err) is ValueError and str(err).startswith("Bu bantta"):
                detail = str(err)
            self.send_bytes(json.dumps({"error": detail}).encode(), mime, 400)
            return
        self.send_bytes(response, mime)


if __name__ == "__main__":
    if not (ROOT / "models/final_model.joblib").is_file():
        raise SystemExit("models/final_model.joblib bulunamadı. Eğitim yapılmış projenizi seçin.")
    print("BankTech modeli yükleniyor…")
    bundle = model_store.load_bundle()
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = "127.0.0.1:" + str(server.server_port)
        url = "http://" + host
        print("BankTech", url, "\nBu pencereyi açık bırakın. Durdurmak için Ctrl+C kullanın.")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
