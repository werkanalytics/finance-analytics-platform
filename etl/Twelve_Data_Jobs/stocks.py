from sqlalchemy import text
from etl.database import get_engine
import logging
import os
import requests
import pandas as pd
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)

url = "https://api.twelvedata.com/stocks"


def validate_stocks(row: dict) -> None:
    for column in ["symbol", "name", "currency"]:
        if not isinstance(row.get(column), str) or not row[column].strip():
            raise ValueError(f"{column} not found")


def load_stocks():
    logger.info("stocks etl started")

    try:
        api_key = os.getenv("TWELVE_DATA_KEY")

        if not api_key:
            raise ValueError("API key cannot be found")

        engine = get_engine()

        response = requests.get(
            url=url,
            headers={"Authorization": f"apikey {api_key}"},
            timeout=30
        )

        response.raise_for_status()
        result = response.json()

        if result.get("status") == "error":
            raise RuntimeError(
                result.get("message", "API error")
            )

        records = result.get("data")

        if not isinstance(records, list):
            raise ValueError("Unexpected API response format")

        df = pd.DataFrame(records)

        if df.empty:
            raise ValueError("API returned empty dataset")

        expected_columns = [
            "symbol",
            "name",
            "currency",
            "exchange",
            "country",
            "type"
        ]

        missing_columns = set(expected_columns) - set(df.columns)

        if missing_columns:
            raise ValueError(
                f"Missing columns: {missing_columns}"
            )

        df = df[expected_columns].copy()

        records = df.astype(object).where(
            pd.notna(df), None
        ).to_dict(orient="records")

        for row in records:
            validate_stocks(row)

            if not isinstance(row.get("exchange"), str) or not row["exchange"].strip():
                raise ValueError("exchange not found")

        if df.duplicated(subset=["symbol", "exchange"]).any():
            raise ValueError("Duplicate stock records found")

        query = text("""
            INSERT INTO src.stocks AS target (
                symbol,
                name,
                currency,
                exchange,
                country,
                type,
                created_date,
                updated_date,
                deleted_date,
                etl_date
            )
            VALUES (
                :symbol,
                :name,
                :currency,
                :exchange,
                :country,
                :type,
                CURRENT_TIMESTAMP,
                NULL,
                NULL,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (symbol, exchange)
            DO UPDATE SET
                name = EXCLUDED.name,
                currency = EXCLUDED.currency,
                country = EXCLUDED.country,
                type = EXCLUDED.type,
                updated_date = CURRENT_TIMESTAMP,
                etl_date = CURRENT_TIMESTAMP
            WHERE
                target.name IS DISTINCT FROM EXCLUDED.name
                OR target.currency IS DISTINCT FROM EXCLUDED.currency
                OR target.country IS DISTINCT FROM EXCLUDED.country
                OR target.type IS DISTINCT FROM EXCLUDED.type
        """)

        with engine.begin() as conn:
            conn.execute(query, records)

        logger.info(
            "stocks etl completed. Source rows: %s",
            len(records)
        )

    except Exception:
        logger.exception("stocks etl failed")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_stocks()