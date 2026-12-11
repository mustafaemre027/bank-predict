import pandas as pd
import pytest

from src.campaign import CURVE_POINTS, expected_acceptance_curve, plan_calls

PROBABILITIES = pd.Series([0.1, 0.9, 0.5, 0.3])
LIST_MEAN = 0.45


def test_plan_sums_the_highest_probabilities_and_compares_with_random_calls_from_the_same_list() -> None:
    plan = plan_calls(PROBABILITIES, call_count=2)

    assert plan.call_count == 2
    assert plan.expected_acceptances == pytest.approx(0.9 + 0.5)
    assert plan.random_expected_acceptances == pytest.approx(2 * LIST_MEAN)
    assert plan.lift == pytest.approx(1.4 / 0.9)


@pytest.mark.parametrize("call_count", [0, 5])
def test_plan_rejects_a_call_count_outside_the_list(call_count) -> None:
    with pytest.raises(ValueError, match="1 ile 4 arasında"):
        plan_calls(PROBABILITIES, call_count=call_count)


def test_curve_is_cumulative_and_both_lines_meet_at_the_whole_list() -> None:
    curve = expected_acceptance_curve(PROBABILITIES)

    assert curve["call_count"].tolist() == [1, 2, 3, 4]
    assert curve["model"].tolist() == pytest.approx([0.9, 1.4, 1.7, 1.8])
    assert curve["random"].tolist() == pytest.approx([0.45, 0.9, 1.35, 1.8])


def test_curve_of_a_long_list_is_sampled_but_keeps_both_ends() -> None:
    probabilities = pd.Series([0.2] * 10_000)

    curve = expected_acceptance_curve(probabilities)

    assert len(curve) <= CURVE_POINTS
    assert curve["call_count"].iloc[0] == 1 and curve["call_count"].iloc[-1] == len(probabilities)
    assert curve["model"].iloc[-1] == pytest.approx(probabilities.sum())
