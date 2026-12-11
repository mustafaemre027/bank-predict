"""Kampanya planlayıcı: olasılığa göre sıralanmış listede ilk N müşteri arandığında beklenen kabul sayısı.

Final modelin olasılıkları kalibre edildiği için bir grubun olasılıkları toplamı, o gruptaki beklenen kabul sayısını verir. Karşılaştırma
için aynı listeden rastgele seçilen N müşteride beklenen kabul sayısı N × listedeki ortalama olasılıktır. Bütün liste arandığında iki
değer eşitlenir.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Grafikte çizilen en fazla nokta sayısı. Uzun listelerde (ör. 45.211 satır) eğri bu kadar noktayla örneklenir.
CURVE_POINTS = 200


@dataclass(frozen=True)
class CallPlan:
    call_count: int
    expected_acceptances: float
    random_expected_acceptances: float

    @property
    def lift(self) -> float:
        """Modelle aramanın rastgele aramaya göre kaç kat kabul getirdiği."""
        return self.expected_acceptances / self.random_expected_acceptances


def _ranked(probabilities: pd.Series) -> np.ndarray:
    return np.sort(probabilities.to_numpy(dtype=float))[::-1]


def plan_calls(probabilities: pd.Series, call_count: int) -> CallPlan:
    """Olasılığı en yüksek `call_count` müşteri arandığında beklenen kabul sayısı ve aynı listeden rastgele aramayla karşılaştırması."""
    ranked = _ranked(probabilities)
    if not 1 <= call_count <= len(ranked):
        raise ValueError(f"Aranacak müşteri sayısı 1 ile {len(ranked)} arasında olmalı, {call_count} verildi.")
    return CallPlan(call_count, float(ranked[:call_count].sum()), call_count * float(ranked.mean()))


def expected_acceptance_curve(probabilities: pd.Series) -> pd.DataFrame:
    """Arama sayısına göre beklenen kabul: model sıralamasıyla (`model`) ve rastgele aramayla (`random`). İlk ve son nokta her zaman vardır."""
    ranked = _ranked(probabilities)
    call_counts = np.unique(np.linspace(1, len(ranked), num=min(len(ranked), CURVE_POINTS)).round().astype(int))
    return pd.DataFrame({"call_count": call_counts, "model": ranked.cumsum()[call_counts - 1], "random": call_counts * ranked.mean()})


__all__ = ["CURVE_POINTS", "CallPlan", "expected_acceptance_curve", "plan_calls"]
