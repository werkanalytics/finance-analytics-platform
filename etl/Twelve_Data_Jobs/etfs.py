
import logging
import os

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text

from etl.database import get_engine

load_dotenv()
logger = logging.getLogger(__name__)


def validate_etfs(row:dict) ->bool:
    for column in ["symbol","currency"]:
        if not isinstance(row.get(column),str) or not row[column].strip():
            raise ValueError(f"{column} not found")
    
    return True
    
    


class TwelveDataEtfsClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com"

    def get_etfs(self):
        logger.info("ETFs ETL started")

        response = requests.get(
            url=f"{self.base_url}/etfs",
            headers={
                "Authorization": f"apikey {self.api_key}"
            },
            timeout=30
        )

        response.raise_for_status()
        result = response.json()

        if isinstance(result, dict):
            if result.get("status") == "error":
                raise RuntimeError(result.get("message", "API hatası"))

            records = result.get("data")
        elif isinstance(result, list):
            records = result
        else:
            raise ValueError("Unexpected API response format")

        if not isinstance(records, list):
            raise ValueError("Expected ETF records as a list")
        
        

        df = pd.DataFrame(records)
        
        

        if df.empty:
            raise ValueError("API returned empty dataset")
        
        
           
        expected_columns = [
            "symbol",
            "name",
            "currency",
            "exchange",
            "mic_code",
            "country",
            "figi_code",
            "cfi_code",
            "isin",
            "cusip"
        ]
        
        missing_columns = set(expected_columns) - set(df.columns)
        
        if missing_columns:
            raise ValueError(f"Missing Columns:{missing_columns}")
        
        records = df.to_dict(orient="records")
        
        for row in records:
            validate_etfs(row=row)

        if df["symbol"].duplicated().any():
            raise ValueError("duplicate crypto symbol found")  
                    
        df = df[expected_columns].copy()
        
        query = text("""
                     INSERT INTO src.etfs as target(
                         symbol,
                         name,
                         currency,
                         exchange,
                         mic_code,
                         country,
                         figi_code,
                         cfi_code,
                         isin,
                         cusip,
                         created_date,
                         updated_date,
                         deleted_date,
                         etl_date
                     )
                     
                     VALUES(
                         :symbol,
                         :name,
                         :currency,
                         :exchange,
                         :mic_code,
                         :country,
                         :figi_code,
                         :cfi_code,
                         :isin,
                         :cusip,
                         CURRENT_DATE,
                         NULL,
                         NULL,
                         CURRENT_DATE
                     )
                     
                     ON CONFLICT(symbol)
                     DO UPDATE SET
                     name = exclude.name
                     update_date = CURRENT_TIMESTAMP
                     etl_date = CURRENT_TIMESTAMP
                     
                     WHERE
                        target.name IS DISTINCT FROM EXCLUDED.name
                        OR target.currency IS DISTINCT FROM EXCLUDED.currency
                        OR target.exchange IS DISTINCT FROM EXCLUDED.exchange
                        OR target.mic_code IS DISTINCT FROM EXCLUDED.mic_code
                        OR target.country IS DISTINCT FROM EXCLUDED.country
                        OR target.figi_code IS DISTINCT FROM EXCLUDED.figi_code
                        OR target.cfi_code IS DISTINCT FROM EXCLUDED.cfi_code
                        OR target.isin IS DISTINCT FROM EXCLUDED.isin
                        OR target.cusip IS DISTINCT FROM EXCLUDED.cusip
                     
                     """)
        

        engine = get_engine()
        
        with engine.begin() as conn:
            conn.execute(query,records)
            
        logger.info("ETFs ETL completed. Rows: %s", len(records))


def load_crypto_etfs():
    api_key = os.getenv("TWELVE_DATA_KEY")

    if not api_key:
        raise ValueError("API key not found")

    client = TwelveDataEtfsClient(api_key = api_key)
    client.get_etfs()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_crypto_etfs()
