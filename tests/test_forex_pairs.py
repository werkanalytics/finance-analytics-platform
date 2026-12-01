import pytest
from unittest.mock import patch
from unittest.mock import Mock
from etl.Twelve_Data_Jobs.forex_pairs import validate_forex_pairs, load_forex_pairs, TwelveDataForexPairsClient
import requests

@pytest.fixture
def valid_forex_pairs():
    return{
        "symbol":"USD"
    }

def test_valid_forex_pairs(valid_forex_pairs):
    assert validate_forex_pairs(valid_forex_pairs) is True
    

@pytest.mark.parametrize(
    "column",["symbol"]
)

@pytest.mark.parametrize(
    "invalid_column",[None,123,"  "]
)


def test_invalid_forex_pairs(column,invalid_column,valid_forex_pairs):
    valid_forex_pairs[column] = invalid_column
    
    with pytest.raises(ValueError, match=f"{column} not found"):
        validate_forex_pairs(valid_forex_pairs)
    
def test_missing_api(monkeypatch):
    monkeypatch.delenv("TWELVE_DATA_KEY",match="API Key")
    load_forex_pairs()
    
    
def test_get_exchanges():
    response = Mock()
    
    response.json.return_value = {
        "status":"error",
        "message":"Invalid Api Key"
    }
    
    with patch(
        "etl.Twelve_Data_Jobs.forex_pairs.requests.get", return_value = response
    ) as mock_get:
        
        
        client = TwelveDataForexPairsClient("fake_key")
        with pytest.raises(RuntimeError, match="Invalid Api key"):
            client.get_exchanges()
            
        mock_get.assert_called_once_with(
            url = "https://api.twelvedata.com/exchanges",
            Autheaders={"Authorization": "apikey fake_key"},
            timeout=30
        )
        
        
        
        
                    
               
    
     



