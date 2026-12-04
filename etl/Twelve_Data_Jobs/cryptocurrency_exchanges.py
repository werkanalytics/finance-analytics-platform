
import logging
import os

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text

from etl.database import get_engine

load_dotenv()

def validate_cryptocurrency_exchanges(row:dict) -> bool:
    for column in["name"]:
        if not isinstance(row.get(column),str) or not row[column].strip():
            raise ValueError(f"{column} cannot be empty")
        
        return True
    

logger = logging.getLogger(__name__)

URL = "https://api.twelvedata.com/cryptocurrency_exchanges"

class TwelveDataCryptoCurrencyExchanges:
    def __init__(self,api_key:str, base_url:str):
        self.api_key = api_key
        self.base_url = base_url
    
    def get_crypto_currency_exchanges(self):
        logger.info("Crypto Currency Exchanges ETL started")
        
        try:
            engine = get_engine()
            response = requests.get(
                url=f"{self.base_url}/cryptocurrency_exchanges",
                headers={
                    "Authorization": f"apikey {self.api_key}"
                },
                timeout=30
                
            )
            
            response.raise_for_status()
            result = response.json()
            
            if isinstance(result,dict):
                if result.get("status") == "error":
                    raise RuntimeError(result.get("message","API error"))
                
                records = result.get("data")
                
            elif isinstance(result,list):
                records = result
                
            else:
                raise ValueError("Unexpected API response format")
            
            if not isinstance(records, list):
                raise ValueError("Expected crypto currency exchanges records as a list")
                    
            
            df = pd.DataFrame(records)
            
            if df.empty:
                raise ValueError("API returned empty dataset")
            
            expected_columns = ["name"]
            
            missing_columns = set(expected_columns) - set(df.columns)
            
            if missing_columns:
                raise ValueError(f"Missing Columns:{missing_columns}")
            
            
            
            df = df[expected_columns].copy()
            
            records = df.to_dict(orient="records")
            
            for row in records:
                validate_cryptocurrency_exchanges(row = row)
                
            
            if df["name"].duplicated().any():
                raise ValueError("Duplicate crypto name found")
            
            query = text("""
                        
                         INSERT INTO src.cryptocurrency_exchanges AS target(
                         name,
                         created_date,
                         updated_date,
                         deleted_date,
                         etl_date
                        )
                        
                        VALUES(
                            :name,
                            CURRENT_TIMESTAMP,
                            NULL,
                            NULL,
                            CURRENT_TIMESTAMP
                        )
                        
                        ON CONFLICT(NAME) 
                        DO UPDATE SET
                        name = excluded.name,
                        update_date = CURRENT_TIMESTAMP,
                        etl_date = CURRENT_TIMESTAMP
                        
                        WHERE target.name IS DISTINCT FROM excluded.name
                    """)
            
            with engine.begin() as conn:
                conn.execute(query,records)
                
            logger.info("Crypto currency exchanges etl completed. Inşut rows: %s",
                        len(records))

        except Exception:
            logger.exception("Crypto currency exchanges etl failed")   
            raise
        
        
def load_cryptocurrency_exchange():
    api_key = os.getenv("TWELVE_DATA_KEY")
    
    if not api_key:
        raise ValueError("API Key not found")
    
    client = TwelveDataCryptoCurrencyExchanges(
        api_key=api_key,
        base_url= "https://api.twelvedata.com"
    )
    
    client.get_crypto_currency_exchanges()
    
if __name__ == "__main__":
    logging.basicConfig(level = logging.INFO)
    load_cryptocurrency_exchange()
    
        
            
             
            
            
            
            
                
            
            
            
        
        
        
        
        


