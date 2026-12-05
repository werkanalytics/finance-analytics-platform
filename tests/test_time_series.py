import pytest
from unittest.mock import patch

from etl.Twelve_Data_Jobs.time_series import (
    validate_time_series,
    load_time_series
)


@pytest.fixture
def valid_time_series():
    return {
        "symbol": "AAPL",
        "exchange": "NASDAQ",
        "interval": "1day",
        "currency": "USD",
        "price_datetime": "2026-12-01",
        "open": 250.0,
        "high": 260.0,
        "low": 245.0,
        "close": 255.0,
        "volume": 1000000
    }


def test_valid_time_series(valid_time_series):
    validate_time_series(valid_time_series)


@pytest.mark.parametrize(
    "column",
    [
        "symbol",
        "exchange",
        "interval",
        "price_datetime"
    ]
)
@pytest.mark.parametrize(
    "invalid_value",
    [
        "",
        None,
        "   "
    ]
)
def test_invalid_time_series(
    valid_time_series,
    column,
    invalid_value
):
    valid_time_series[column] = invalid_value

    with pytest.raises(ValueError):
        validate_time_series(valid_time_series)


@pytest.mark.parametrize(
    "column",
    [
        "symbol",
        "exchange",
        "interval",
        "price_datetime",
        "open",
        "high",
        "low",
        "close"
    ]
)
def test_missing_column(valid_time_series, column):
    del valid_time_series[column]

    with pytest.raises(ValueError):
        validate_time_series(valid_time_series)


@pytest.mark.parametrize(
    "column",
    ["open", "high", "low", "close"]
)
def test_invalid_price(valid_time_series, column):
    valid_time_series[column] = None

    with pytest.raises(ValueError):
        validate_time_series(valid_time_series)


def test_invalid_high_low(valid_time_series):
    valid_time_series["high"] = 200
    valid_time_series["low"] = 250

    with pytest.raises(ValueError):
        validate_time_series(valid_time_series)


def test_negative_volume(valid_time_series):
    valid_time_series["volume"] = -100

    with pytest.raises(ValueError):
        validate_time_series(valid_time_series)


def test_null_volume(valid_time_series):
    valid_time_series["volume"] = None

    validate_time_series(valid_time_series)


def test_missing_api_key():
    with (
        patch(
            "etl.Twelve_Data_Jobs.time_series.os.getenv",
            return_value=None
        ),
        pytest.raises(ValueError, match="API key")
    ):
        load_time_series()