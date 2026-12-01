import pytest
from unittest.mock import patch
from unittest.mock import Mock
from etl.Twelve_Data_Jobs.etfs import validate_etfs, load_crypto_etfs,TwelveDataEtfsClient
import requests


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
    "invalid_value", [None,"  ",123]
)

def test_invalid_etfs(valid_etfs, column, invalid_value):
    valid_etfs[column] = invalid_value
    
    with pytest.raises(ValueError, match=f"{column} not found"):
        validate_etfs(valid_etfs)

def test_missing_api(monkeypatch):
   monkeypatch.delenv("TWELVE_DATA_KEY", raising = False)
   with pytest.raises(ValueError, match="API key"):
       load_crypto_etfs()
        
def test_get_etfs():
    
    response = Mock()
    
    response.json.return_value = {
        "status":"error",
        "message":"Invalid Api Key"
    }
    
    with patch(
        "etl.Twelve_Data_Jobs.etfs.requests.get",
         return_value = response
    ) as mock_get:
        
            client = TwelveDataEtfsClient("fake_key")
            
            with pytest.raises(
                RuntimeError, 
                match="Invalid Api Key"
            ):
                client.get_etfs()
            
            mock_get.assert_called_once_with(
                url="https://api.twelvedata.com/etfs",
                headers={"Authorization": "apikey fake_key"},
                timeout=30
            )
            
            
            
                
        
    
          
    
    
    
   

    