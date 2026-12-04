import json
import logging
import os

import pandas as pd
import requests
from sqlalchemy import text

from etl.database import get_engine
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def validate_crypto_symbol(row: dict) -> bool:

    for column in ["symbol", "currency_base", "currency_quote"]:

        if not isinstance(row.get(column), str) or not row[column].strip():
            raise ValueError(f"{column} cannot be empty")

    if not isinstance(row.get("available_exchanges"), list):
        raise ValueError("available_exchanges must be a list")

    return True


class TwelveDataCryptoCurrencies:

    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url

    def get_crypto_currencies(self):

        logger.info("Crypto Currencies ETL started")

        try:

            engine = get_engine()

            response = requests.get(
                url=f"{self.base_url}/cryptocurrencies",
                headers={
                    "Authorization": f"apikey {self.api_key}"
                },
                timeout=30
            )

            response.raise_for_status()
            result = response.json()
            
        
                
            if result.get("status") == "error":
                raise RuntimeError(
                    result.get("message", "API error")
                )

            df = pd.DataFrame(result["data"])

            if df.empty:
                raise ValueError("API returned empty dataset")

            expected_columns = [
                "symbol",
                "available_exchanges",
                "currency_base",
                "currency_quote"
            ]

            df = df[expected_columns].copy()

            records = df.to_dict(orient="records")

            for row in records:

                validate_crypto_symbol(row)

                row["available_exchanges"] = json.dumps(
                    row["available_exchanges"]
                )

            if df["symbol"].duplicated().any():
                raise ValueError("Duplicate crypto symbols found")

            query = text("""
                INSERT INTO src.crypto_currencies AS target (
                    symbol,
                    available_exchanges,
                    currency_base,
                    currency_quote,
                    created_date,
                    updated_date,
                    deleted_date,
                    etl_date
                )
                VALUES (
                    :symbol,
                    CAST(:available_exchanges AS JSONB),
                    :currency_base,
                    :currency_quote,
                    CURRENT_TIMESTAMP,
                    NULL,
                    NULL,
                    CURRENT_TIMESTAMP
                )
                ON CONFLICT (symbol)
                DO UPDATE SET
                    available_exchanges = EXCLUDED.available_exchanges,
                    currency_base = EXCLUDED.currency_base,
                    currency_quote = EXCLUDED.currency_quote,
                    updated_date = CURRENT_TIMESTAMP,
                    etl_date = CURRENT_TIMESTAMP

                WHERE
                    target.available_exchanges
                        IS DISTINCT FROM EXCLUDED.available_exchanges
                    OR target.currency_base
                        IS DISTINCT FROM EXCLUDED.currency_base
                    OR target.currency_quote
                        IS DISTINCT FROM EXCLUDED.currency_quote
            """)

            with engine.begin() as conn:

                conn.execute(query, records)

            logger.info(
                "Crypto Currencies ETL completed. Input rows: %s",
                len(records)
            )

        except Exception:

            logger.exception("Crypto Currencies ETL failed")
            raise


def load_crypto_currencies():

    api_key = os.getenv("TWELVE_DATA_KEY")

    if not api_key:
        raise ValueError("API key not found")

    client = TwelveDataCryptoCurrencies(
        api_key=api_key,
        base_url="https://api.twelvedata.com"
    )

    client.get_crypto_currencies()


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)
    load_crypto_currencies()