
import logging
import os

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text

from etl.database import get_engine

load_dotenv()

logger = logging.getLogger(__name__)

def validate_exchanges(row:dict) -> bool:
    for column in ["name","country","code"]:
        if not isinstance(row.get(column),str) or not row[column].strip():
            raise ValueError(f"{column} not found")
        
        return True
    


class TwelveDataClientExchanges:

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com"

    def get_exchanges(self):

        logger.info("Crypto exchanges ETL started")

        try:
            response = requests.get(
                url=f"{self.base_url}/exchanges",
                headers={
                    "Authorization": f"apikey {self.api_key}"
                },
                timeout=30
            )

            response.raise_for_status()
            result = response.json()
            
            if isinstance(result,dict):
                if result.get("status") == "error":
                    raise RuntimeError(result.get("message", "API hatası"))
                records = result.get("data")
                
            elif isinstance(result,list):
                records = result
            else:
                raise ValueError("Unexpected API response format")
                
            if not isinstance(records,list):
                raise ValueError("Expected exchanges records as a list")
            

            df = pd.DataFrame(result["data"])
            
            records = df.to_dict(orient="records")
            
            for row in records:
                validate_exchanges(row = row)
                
            if df["name"].duplicated().any():
                raise ValueError("duplicate name symbol found!")   

            if df.empty:
                raise ValueError("API returned empty dataset")
            
            

            expected_columns = [
                 "name", "code", "country", "timezone"
            ]

            df = df[expected_columns].copy()
            
            missing_columns = set(expected_columns) - set(df.columns)
            
            if missing_columns is True:
                raise ValueError(f"Missing columns : {missing_columns}")
            
            query = text("""
                         INSERT INTO src.exchanges as target(
                             name,
                             code,
                             country,
                             timezone,
                             created_date,
                             updated_date,
                             deleted_date,
                         )   etl_date
                         
                         VALUES(
                             :name,
                             :code,
                             :country,
                             :timezone
                             CURRENT_DATE
                             NULL,       
                             NULL,       
                             CURRENT_DATE
                        )  
                        
                        ON CONFLICT(name) DO UPDATE SET
                        name = excluded.name
                        code = excluded.code
                        country = excluded.country
                        timezone = excluded.timezone
                        update_date = CURRENT_TIMESTAMP
                        etl_date = CURRENT_TIMESTAMP  
                        
                        where target.name is distinct from excluded.name
                              or target.code is distinct from excluded.code
                              or target.country is distinct from excluded.country
                              or target.timezone is distinct from excluded.timezone 
                        
                    """)

            

            engine = get_engine()
            
            with engine.begin() as conn:
                conn.execute(query,records)
                
            

            

            logger.info(
                "Exchanges ETL completed. Rows: %s",
                len(df)
            )

        except requests.exceptions.RequestException:
            logger.exception("HTTP request failed")
            raise

        except (ValueError, RuntimeError, KeyError):
            logger.exception("API response processing failed")
            raise

        except Exception:
            logger.exception("Exchanges ETL failed")
            raise


def load_crypto_exchanges():
    api_key = os.getenv("TWELVE_DATA_KEY")

    if not api_key:
        raise ValueError("API key bulunamadı")

    client = TwelveDataClientExchanges(api_key)
    client.get_exchanges()
    
    
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_crypto_exchanges()
