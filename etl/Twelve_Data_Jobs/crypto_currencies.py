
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
    if not isinstance(row.get("symbol"), str) or not row["symbol"].strip():
        raise ValueError("symbol not found")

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
                    result.get("message", "API hatası")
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

            
            for row in df.to_dict(orient="records"):
                validate_crypto_symbol(row)

            df["available_exchanges"] = (
                df["available_exchanges"].apply(json.dumps)
            )

            with engine.begin() as conn:
                df.to_sql(
                    name="tmp_crypto_currencies",
                    con=conn,
                    schema="src",
                    if_exists="replace",
                    index=False
                )

                conn.execute(text("""
                    TRUNCATE TABLE src.crypto_currencies
                    RESTART IDENTITY
                """))

                conn.execute(text("""
                    INSERT INTO src.crypto_currencies (
                        symbol,
                        available_exchanges,
                        currency_base,
                        currency_quote
                    )
                    SELECT
                        symbol,
                        available_exchanges::jsonb,
                        currency_base,
                        currency_quote
                    FROM src.tmp_crypto_currencies
                """))

                conn.execute(text("""
                    DROP TABLE src.tmp_crypto_currencies
                """))

            logger.info(
                "Crypto Currencies ETL completed. Rows: %s",
                len(df)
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