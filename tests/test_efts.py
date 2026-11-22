import pytest
from unittest.mock import patch
from etl.Twelve_Data_Jobs.etfs import validate_etfs, load_crypto_etfs



@pytest.fixture
def valid_etfs():
    return{
       "symbol": "BTC/USD",
       "currency": "BTC"
     }
    
def test_valid_etfs(valid_etfs):
    assert validate_etfs(valid_etfs) is True
    

@pytest.mark.parametrize(
    "column",["symbol","currency"]
 
  
)

@pytest.mark.parametrize(
    "invalid_value", [None,"  ","123"]
)

def test_invalid_etfs(valid_etfs, column, invalid_value):
    valid_etfs[column] = invalid_value
    
    with pytest.raises(ValueError, match=f"{column} not found"):
        validate_etfs(valid_etfs)
    

