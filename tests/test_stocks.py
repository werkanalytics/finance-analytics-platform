import pytest
from unittest.mock import patch,Mock
from etl.Twelve_Data_Jobs.stocks import load_stocks, validate_stocks
import requests


@pytest.fixture
def valid_stocks():
    return{
            "name": "NASDAQ",
            "country": "United States",
            "code": ""
          }
    
def test_valid_exchanges(valid_exchanges):
    assert validate_stocks(valid_exchanges) is True
    
@pytest.mark.parametrize(
    "column",["name","country","code"]
)

@pytest.mark.parametrize(
    "invalid_exchanges",[None,"123"," "]
)


def test_invalid_exchanges(valid_exchanges,column,invalid_exchanges):
    valid_exchanges[column] = invalid_exchanges
    with pytest.raises(ValueError, match=f"{column} not found"):
        validate_stocks(valid_exchanges)
    
    
def test_missing_api(monkeypatch):
    monkeypatch.delenv("TWELVE_DATA_KEY",match = "API Key")
    load_stocks()
    
    
def test_get_stocks():
    response = Mock()
    
    response.json.return_value = {
        "status" : "error",
        "message":"Invalid Api key"
    }
    
