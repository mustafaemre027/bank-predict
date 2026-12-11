import pandas as pd
import pytest

from src.config import FEATURE_COLUMNS
from src.demo_data import EXAMPLE_LIST_SIZE, example_customer_list, example_customers, load_test_customers
from src.predict_service import BAND_HIGH, BAND_LOW, predict_customer
from tests.test_predict_service import PREDICT_CUSTOMER, make_bundle

TEST_ROWS = 9043


@pytest.fixture(scope="module")
def bundle():
    return make_bundle()


@pytest.fixture(scope="module")
def test_customers() -> pd.DataFrame:
    return load_test_customers()


def test_test_customers_are_the_held_out_part_with_model_columns_only(test_customers) -> None:
    assert len(test_customers) == TEST_ROWS
    assert list(test_customers.columns) == FEATURE_COLUMNS


def test_each_example_customer_falls_into_its_own_band(bundle, test_customers) -> None:
    examples = example_customers(test_customers, bundle)

    assert {BAND_HIGH, BAND_LOW} <= set(examples)
    assert {band: predict_customer(customer, bundle).band for band, customer in examples.items()} == {band: band for band in examples}


def test_example_customers_use_plain_python_values(bundle) -> None:
    customers = pd.DataFrame([PREDICT_CUSTOMER, {**PREDICT_CUSTOMER, "poutcome": "failure"}])

    examples = example_customers(customers, bundle)

    assert all(type(value) in (int, str) for customer in examples.values() for value in customer.values())


def test_example_list_is_a_fixed_sample_of_the_test_customers(test_customers) -> None:
    first = example_customer_list(test_customers)

    assert len(first) == EXAMPLE_LIST_SIZE
    assert first.index.isin(test_customers.index).all()
    assert first.equals(example_customer_list(test_customers))
