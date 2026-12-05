import logging
import os
import pandas as pd
import requests

from dotenv import load_dotenv
from sqlalchemy import text
from etl.database import get_engine

load_dotenv()

logger = logging.getLogger(__name__)


def validate_time_series(row: dict) -> None:

    for column in [
        "symbol",
        "exchange",
        "interval",
        "price_datetime"
    ]:
        if pd.isna(row.get(column)) or not str(row[column]).strip():
            raise ValueError(f"{column} not found")

    for column in ["open", "high", "low", "close"]:
        if pd.isna(row.get(column)):
            raise ValueError(f"{column} not found")

    if row["high"] < row["low"]:
        raise ValueError("High price cannot be lower than low price")

    if row["volume"] is not None and row["volume"] < 0:
        raise ValueError("Volume cannot be negative")


class TwelveDataTimeSeriesClient:

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com"

    def get_time_series(
        self,
        symbol,
        exchange,
        interval="1day",
        outputsize=5000
    ):

        logger.info(
            "Time series ETL started. Symbol: %s",
            symbol
        )

        try:

            response = requests.get(
                url=f"{self.base_url}/time_series",
                headers={
                    "Authorization": f"apikey {self.api_key}"
                },
                params={
                    "symbol": symbol,
                    "exchange": exchange,
                    "interval": interval,
                    "outputsize": outputsize
                },
                timeout=30
            )

            response.raise_for_status()

            result = response.json()

            if result.get("status") == "error":
                raise RuntimeError(
                    result.get("message", "API error")
                )

            meta = result.get("meta", {})
            values = result.get("values", [])

            if not isinstance(values, list) or not values:
                raise ValueError("API returned empty dataset")

            df = pd.DataFrame(values)

            df["symbol"] = meta.get("symbol", symbol)
            df["exchange"] = meta.get("exchange", exchange)
            df["interval"] = meta.get("interval", interval)
            df["currency"] = meta.get("currency")

            df = df.rename(
                columns={"datetime": "price_datetime"}
            )

            if "volume" not in df.columns:
                df["volume"] = None

            expected_columns = [
                "symbol",
                "exchange",
                "interval",
                "currency",
                "price_datetime",
                "open",
                "high",
                "low",
                "close",
                "volume"
            ]

            missing_columns = set(expected_columns) - set(df.columns)

            if missing_columns:
                raise ValueError(
                    f"Missing columns: {missing_columns}"
                )

            df = df[expected_columns].copy()

            df["price_datetime"] = pd.to_datetime(
                df["price_datetime"],
                errors="raise"
            )

            for column in [
                "open", "high", "low", "close", "volume"
            ]:
                df[column] = pd.to_numeric(
                    df[column],
                    errors="raise"
                )

            records = df.astype(object).where(
                pd.notna(df), None
            ).to_dict(orient="records")

            for row in records:
                validate_time_series(row)

            if df.duplicated(
                subset=[
                    "symbol",
                    "exchange",
                    "interval",
                    "price_datetime"
                ]
            ).any():
                raise ValueError(
                    "Duplicate time series records found"
                )

            query = text("""
                INSERT INTO src.price_history AS target (
                    symbol,
                    exchange,
                    interval,
                    currency,
                    price_datetime,
                    open,
                    high,
                    low,
                    close,
                    volume,
                    created_date,
                    updated_date,
                    deleted_date,
                    etl_date
                )
                VALUES (
                    :symbol,
                    :exchange,
                    :interval,
                    :currency,
                    :price_datetime,
                    :open,
                    :high,
                    :low,
                    :close,
                    :volume,
                    CURRENT_TIMESTAMP,
                    NULL,
                    NULL,
                    CURRENT_TIMESTAMP
                )
                ON CONFLICT (
                    symbol,
                    exchange,
                    interval,
                    price_datetime
                )
                DO UPDATE SET
                    currency = EXCLUDED.currency,
                    open = EXCLUDED.open,
                    high = EXCLUDED.high,
                    low = EXCLUDED.low,
                    close = EXCLUDED.close,
                    volume = EXCLUDED.volume,
                    updated_date = CURRENT_TIMESTAMP,
                    etl_date = CURRENT_TIMESTAMP
                WHERE
                    target.currency IS DISTINCT FROM EXCLUDED.currency
                    OR target.open IS DISTINCT FROM EXCLUDED.open
                    OR target.high IS DISTINCT FROM EXCLUDED.high
                    OR target.low IS DISTINCT FROM EXCLUDED.low
                    OR target.close IS DISTINCT FROM EXCLUDED.close
                    OR target.volume IS DISTINCT FROM EXCLUDED.volume
            """)

            
            
            
                
                
                

            logger.info(
                "Time series ETL completed. Symbol: %s, Source rows: %s",
                symbol,
                len(records)
            )

        except requests.RequestException:
            logger.exception("HTTP request failed")
            raise

        except (ValueError, RuntimeError, KeyError):
            logger.exception("API response processing failed")
            raise

        except Exception:
            logger.exception("Time series ETL failed")
            raise


def load_time_series():
    engine = get_engine()
    with engine.begin() as conn:
        stocks = conn.execute(text(""" SELECT DISTINCT symbol,exchange FROM src.stocks""")).mappings().all()
                        
    
        
                

    api_key = os.getenv("TWELVE_DATA_KEY")

    if not api_key:
        raise ValueError("API key not found")

    client = TwelveDataTimeSeriesClient(
        api_key=api_key
    )
    
    for stock in stocks:
        client.get_time_series(
            symbol=stock["symbol"],
            exchange=stock["exchange"],
            interval="1day"
        )

    

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_time_series()