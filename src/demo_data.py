"""Arayüzdeki hazır örnekler: test kısmındaki gerçek müşteriler.

Test kısmı Hafta 8'de bir kez değerlendirildi, model bu müşterileri eğitimde görmedi. Örnekler veriden seçilir, olasılıkları ve bantları
her seferinde modelle hesaplanır, elle yazılmaz.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import FEATURE_COLUMNS, RANDOM_STATE
from src.data_loader import load_raw
from src.model_store import ModelBundle
from src.predict_service import BAND_HIGH, BAND_LOW, BAND_MEDIUM, predict_batch
from src.preprocessing import split_train_test

EXAMPLE_LIST_SIZE = 200
EXAMPLE_BANDS = [BAND_HIGH, BAND_MEDIUM, BAND_LOW]


def load_test_customers() -> pd.DataFrame:
    """Modelin eğitimde görmediği test kısmı (eğitimdeki bölmeyle aynı), yalnızca model değişkenleri."""
    return split_train_test(load_raw()).X_test[FEATURE_COLUMNS]


def _plain(value: object) -> object:
    return value.item() if isinstance(value, np.generic) else value


def example_customers(customers: pd.DataFrame, bundle: ModelBundle) -> dict[str, dict[str, object]]:
    """Her olasılık bandından bir müşteri: bant içinde olasılığı ortanca olan. Hiç müşterisi olmayan bant atlanır."""
    ranked = predict_batch(customers, bundle)
    examples = {}
    for band in EXAMPLE_BANDS:
        members = ranked[ranked["band"] == band]
        if members.empty:
            continue
        middle = members.iloc[len(members) // 2]
        examples[band] = {column: _plain(middle[column]) for column in FEATURE_COLUMNS}
    return examples


def example_customer_list(customers: pd.DataFrame, size: int = EXAMPLE_LIST_SIZE) -> pd.DataFrame:
    """Liste sıralama denemesi için sabit (random_state) bir örneklem."""
    return customers.sample(n=min(size, len(customers)), random_state=RANDOM_STATE)


__all__ = ["EXAMPLE_BANDS", "EXAMPLE_LIST_SIZE", "example_customer_list", "example_customers", "load_test_customers"]
