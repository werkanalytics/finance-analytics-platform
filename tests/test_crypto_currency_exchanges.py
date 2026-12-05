import pytest
from unittest.mock import patch
from etl.Twelve_Data_Jobs.cryptocurrency_exchanges import (
validate_cryptocurrency_exchanges, 
load_cryptocurrency_exchange, 
TwelveDataCryptoCurrencyExchanges
)



@pytest.fixture(params=["Binance","Coinbase","Kraken","KuCoin"])
def valid_cryptocurrency_exchanges(request):
    return{
        "name":request.params
    }
    
def test_valid_cryptocurrency_exchanges(valid_cryptocurrency_exchanges):
    validate_cryptocurrency_exchanges(valid_cryptocurrency_exchanges)
    
@pytest.mark.parametrize("invalid_name",
                         [
    None,
    "",
    "  ",
    123,
    [],
    {}
   ]
)

def test_invalid_cryptocurrency_exchanges(valid_cryptocurrency_exchanges, invalid_name):
    valid_cryptocurrency_exchanges["name"] = invalid_name
    with pytest.raises(ValueError):
        validate_cryptocurrency_exchanges(valid_cryptocurrency_exchanges)


def test_missing_cryptocurrency_exchanges():
    with pytest.raises(ValueError):
        validate_cryptocurrency_exchanges({})
        
def test_missing_api_key():
    with(
        patch(
            "etl.Twelve_Data_Jobs.crypto_currencyexchanges.os.getenv"
        ),
        pytest.raises(ValueError,match="API Key")
    ):
        load_cryptocurrency_exchange()
        


