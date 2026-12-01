import pytest
from unittest.mock import patch,Mock
from etl.Twelve_Data_Jobs.exchanges import load_crypto_exchanges, validate_exchanges,TwelveDataClientExchanges
import requests

@pytest.fixture
def valid_exchanges():
    return{
            "name": "NASDAQ",
            "country": "United States",
            "code": ""
          }
    
def test_valid_exchanges(valid_exchanges):
    assert validate_exchanges(valid_exchanges) is True
    
@pytest.mark.parametrize(
    "column",["name","country","code"]
)

@pytest.mark.parametrize(
    "invalid_exchanges",[None,"123"," "]
)


def test_invalid_exchanges(valid_exchanges,column,invalid_exchanges):
    valid_exchanges[column] = invalid_exchanges
    with pytest.raises(ValueError, match=f"{column} not found"):
        validate_exchanges(valid_exchanges)
    
    
def test_missing_api(monkeypatch):
    monkeypatch.delenv("TWELVE_DATA_KEY",match = "API Key")
    load_crypto_exchanges()
    
    
def test_get_exchanges():
    response = Mock()
    
    response.json.return_value = {
        "status" : "error",
        "message":"Invalid Api key"
    }
    
    with patch(
        "etl.Twelve_Data_Jobs.exchanges.requests.get",
        return_value = response 
    ) as mock_get:
        client = TwelveDataClientExchanges("fake_key")
        
        with pytest.raises(RuntimeError, match="Invalid Api key"):
            client.get_exchanges()
            
        mock_get.assert_called_once_with(
            url = "https://api.twelvedata.com/exchanges",
            Autheaders={"Authorization": "apikey fake_key"},
            timeout=30
        )
            
        
                
                
        
    