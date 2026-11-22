import pytest
from unittest.mock import patch
from etl.Twelve_Data_Jobs.crypto_currencies import validate_crypto_symbol, load_crypto_currencies


@pytest.fixture
def valid_crypto_symbol():
    return {
        "symbol":"BTC/USD"
    }
    
def test_valid_crypto_symbol(valid_crypto_symbol):
    assert validate_crypto_symbol(valid_crypto_symbol) is True
    

@pytest.mark.parametrize(
    "invalid_symbol",
    [
        "",
        None,
        "  ",
        123
    ]
    
)

def test_invalid_crypto_symbol(valid_crypto_symbol, invalid_symbol):
    valid_crypto_symbol["symbol"] = invalid_symbol
    with pytest.raises(ValueError):
        validate_crypto_symbol(valid_crypto_symbol)



def test_missing_crypto_symbol():
    with pytest.raises(ValueError):
        valid_crypto_symbol({})



def test_missing_api_key():
    with (
        patch(
            "etl.Twelve_Data_Jobs.crypto_currencies.os.getenv",
            return_value=None
        ),
        pytest.raises(ValueError, match="API key")
    ):
        load_crypto_currencies()

            
            
        