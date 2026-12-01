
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
        
        for row in df.to_dict(orient="records"):
            validate_etfs(row=row)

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

        df = df[expected_columns].copy()

        engine = get_engine()

        with engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS src"))

            
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS src.etfs (
                    symbol TEXT,
                    name TEXT,
                    currency TEXT,
                    exchange TEXT,
                    mic_code TEXT,
                    country TEXT,
                    figi_code TEXT,
                    cfi_code TEXT,
                    isin TEXT,
                    cusip TEXT
                )
            """))

            df.to_sql(
                name="tmp_etfs",
                con=conn,
                schema="src",
                if_exists="replace",
                index=False
            )

            conn.execute(text("TRUNCATE TABLE src.etfs"))

            conn.execute(text("""
                INSERT INTO src.etfs (
                    symbol, name, currency, exchange,
                    mic_code, country, figi_code,
                    cfi_code, isin, cusip
                )
                SELECT
                    symbol, name, currency, exchange,
                    mic_code, country, figi_code,
                    cfi_code, isin, cusip
                FROM src.tmp_etfs
            """))

            conn.execute(text("DROP TABLE src.tmp_etfs"))

        logger.info("ETFs ETL completed. Rows: %s", len(df))


def load_crypto_etfs():
    api_key = os.getenv("TWELVE_DATA_KEY")

    if not api_key:
        raise ValueError("API key not found")

    client = TwelveDataEtfsClient(api_key)
    client.get_etfs()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_crypto_etfs()
