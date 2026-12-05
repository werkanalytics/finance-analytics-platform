import logging
import os
import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text
from etl.database import get_engine

load_dotenv()

def validate_forex_pairs(row:dict) -> bool:
    for column in["symbol"]:
        if not isinstance(row.get(column),str) or not row[column].strip():
            raise ValueError(f"{column} not found")

    return True
            
    

logger = logging.getLogger(__name__)



class TwelveDataForexPairsClient:
    def __init__(self,api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com/"
        
    
    def get_forex_pairs(self):
        logger.info("forex pairs etl started")
        
        try:
            response = requests.get(
                url=f"{self.base_url}/forex_pairs",
                headers={
                    "Authorization": f"apikey {self.api_key}"
                },
                timeout=30
            )
            
            response.raise_for_status()
            result = response.json()
            
            if isinstance(result,dict):
                if result.get("status") == "error":                       
                    raise RuntimeError(result.get("message","API hatası"))
                records = result.get("data")
                
            elif isinstance(result,list):
                records = result
                
            else:
                raise ValueError("Unexpected API response format")
            
            if not isinstance(records,list):
                raise ValueError("Expected forex pairs records as a list")
            
            
            df = pd.DataFrame(result["data"])
            
            records = df.to_dict(orient="records")
            
            for row in result:
                validate_forex_pairs(row=row)
                
            
            
            if df.empty:
                raise ValueError("API returned empty dataset")
            
            
            expected_columns = ["symbol","currency_group","currency_base","currency_quote"]
            
            missing_columns = set(expected_columns) - set(df.columns)
            
            if missing_columns:
                raise ValueError(f"Missing Columns:{missing_columns}")
            
            df = df[expected_columns].copy()
            
        
            engine = get_engine()
            
            query = text("""
                    INSERT INTO src.forex_pairs AS target (
                        symbol,
                        currency_group,
                        currency_base,
                        currency_quote,
                        created_date,
                        updated_date,
                        deleted_date,
                        etl_date
                    )
                    VALUES (
                        :symbol,
                        :currency_group,
                        :currency_base,
                        :currency_quote,
                        CURRENT_TIMESTAMP,
                        NULL,
                        NULL,
                        CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (symbol)
                    DO UPDATE SET
                        currency_group = EXCLUDED.currency_group,
                        currency_base = EXCLUDED.currency_base,
                        currency_quote = EXCLUDED.currency_quote,
                        updated_date = CURRENT_TIMESTAMP,
                        etl_date = CURRENT_TIMESTAMP
                    WHERE
                        target.currency_group IS DISTINCT FROM EXCLUDED.currency_group
                        OR target.currency_base IS DISTINCT FROM EXCLUDED.currency_base
                        OR target.currency_quote IS DISTINCT FROM EXCLUDED.currency_quote
                """)
                                
            logger.info("Forex pairs etl completed. Rows: %s", len(df))
                
                
        
        except requests.RequestException():
            logger.exception("HTTP request failed")
            raise
        
        except(ValueError,RuntimeError,KeyError):
            logger.exception("API response processing failed")
            
        except Exception:
            logger.exception("ETFs ETL failed")
            raise
        
def load_forex_pairs():
    api_key = os.getenv("TWELVE_DATA_KEY")
    
    if not api_key:
        raise ValueError("API key not found")
    
    client = TwelveDataForexPairsClient(api_key=api_key)
    
    client.get_forex_pairs()
    
if __name__ == "__main__":
    logging.basicConfig(level = logging.INFO)
    load_forex_pairs()
        
    
    
    
    
                              
            
                    