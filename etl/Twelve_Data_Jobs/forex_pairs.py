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
            
            if result.get("status") == "error":
                raise RuntimeError(result.get("message","API hatası"))
            
            df = pd.DataFrame(result["data"])
            
            for row in df.to_dict(orient="records"):
                validate_forex_pairs(row=row)
            
            if df.empty:
                raise ValueError("API returned empty dataset")
            
            
            expected_columns = ["symbol","currency_group","currency_base","currency_quote"]
            
            df = df[expected_columns].copy()
            
            engine = get_engine()
            
            
            
            with engine.begin() as conn:
                df.to_sql(
                    name="tmp_forex_pairs",
                    con=conn,
                    schema="src",
                    if_exists="replace",
                    index=False
                )
                
                
                
                
                
                conn.execute(text("""
                                    TRUNCATE TABLE src.forex_pairs;

                                    INSERT INTO src.forex_pairs (
                                        symbol,
                                        currency_group,
                                        currency_base,
                                        currency_quote
                                    )
                                    SELECT
                                        symbol,
                                        currency_group,
                                        currency_base,
                                        currency_quote
                                    FROM src.tmp_forex_pairs;

                                    DROP TABLE src.tmp_forex_pairs;
                                """))
                
                
                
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
        
    
    
    
    
                              
            
                    