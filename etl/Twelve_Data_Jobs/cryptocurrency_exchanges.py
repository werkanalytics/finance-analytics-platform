
import logging
import os

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text

from etl.database import get_engine

load_dotenv()

logger = logging.getLogger(__name__)

URL = "https://api.twelvedata.com/cryptocurrency_exchanges"


def load_crypto_currency_exchanges():
    logger.info("Crypto Currency Exchanges ETL started")

    try:
        api_key = os.getenv("TWELVE_DATA_KEY")

        if not api_key:
            raise ValueError("API Key cannot be found")

        response = requests.get(
            url=URL,
            headers={"Authorization": f"apikey {api_key}"},
            timeout=30
        )

        response.raise_for_status()
        result = response.json()

        if result.get("status") == "error":
            raise RuntimeError(result.get("message", "API error"))

        df = pd.DataFrame(result["data"])

        if df.empty:
            raise ValueError("API returned empty dataset")

        df = df[["name"]].copy()

        engine = get_engine()

        with engine.begin() as conn:

            df.to_sql(
                name="tmp_cryptocurrency_exchanges",
                con=conn,
                schema="src",
                if_exists="replace",
                index=False
            )

            conn.execute(text("""
                TRUNCATE TABLE src.cryptocurrency_exchanges
                RESTART IDENTITY
            """))

            conn.execute(text("""
                INSERT INTO src.cryptocurrency_exchanges (name)
                SELECT name
                FROM src.tmp_cryptocurrency_exchanges
            """))

            conn.execute(text("""
                DROP TABLE src.tmp_cryptocurrency_exchanges
            """))

        logger.info(
            "Crypto Currency Exchanges ETL completed. Rows: %s",
            len(df)
        )

    except Exception:
        logger.exception("Crypto Currency Exchanges ETL failed")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_crypto_currency_exchanges()
