import pandas as pd
import yfinance as yf
from sqlalchemy import text
from etl.database import get_engine
import logging

logger = logging.getLogger(__name__)


def validate_stock_price(row: dict) -> bool:
    required_columns = [
        "ticker",
        "price_date",
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "volume"
    ]

    for column in required_columns:
        if pd.isna(row.get(column)):
            raise ValueError(f"{column} cannot be null")

    if not isinstance(row["ticker"], str) or not row["ticker"].strip():
        raise ValueError("Ticker cannot be empty")

    if row["volume"] < 0:
        raise ValueError("Volume cannot be negative")

    if row["high_price"] < row["low_price"]:
        raise ValueError("High price cannot be lower than low price")

    return True


def load_stock_prices():
    logger.info("Stock price ETL started")

    try:
        engine = get_engine()

        tickers_df = pd.read_sql(
            "SELECT DISTINCT ticker FROM src.tickers WHERE ticker IS NOT NULL",
            engine
        )

        tickers = tickers_df["ticker"].tolist()

        if not tickers:
            raise ValueError("No tickers found in src.tickers")

        logger.info(
            "Downloading prices for %s tickers",
            len(tickers)
        )

        df = yf.download(
            tickers,
            period="5y",
            auto_adjust=True,
            group_by="ticker",
            multi_level_index=True
        )

        if df.empty:
            raise ValueError(
                "No stock price data returned from yfinance"
            )

        df = df.stack(level=0).reset_index()

        df = df.rename(columns={
            "Date": "price_date",
            "Ticker": "ticker",
            "Open": "open_price",
            "High": "high_price",
            "Low": "low_price",
            "Close": "close_price",
            "Volume": "volume"
        })

        df = df[[
            "price_date",
            "ticker",
            "open_price",
            "high_price",
            "low_price",
            "close_price",
            "volume"
        ]]

        df["price_date"] = pd.to_datetime(
            df["price_date"]
        ).dt.date

        records = df.to_dict(orient="records")

        if not records:
            raise ValueError("No stock price records to load")

        # Validate records before loading
        for row in records:
            validate_stock_price(row)

        query = text("""
            INSERT INTO src.stock_prices AS target (
                price_date,
                ticker,
                open_price,
                high_price,
                low_price,
                close_price,
                volume,
                created_date,
                updated_date,
                deleted_date,
                etl_date
            )
            VALUES (
                :price_date,
                :ticker,
                :open_price,
                :high_price,
                :low_price,
                :close_price,
                :volume,
                CURRENT_TIMESTAMP,
                NULL,
                NULL,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (ticker, price_date)
            DO UPDATE SET
                open_price = EXCLUDED.open_price,
                high_price = EXCLUDED.high_price,
                low_price = EXCLUDED.low_price,
                close_price = EXCLUDED.close_price,
                volume = EXCLUDED.volume,
                updated_date = CURRENT_TIMESTAMP,
                etl_date = CURRENT_TIMESTAMP

            WHERE
                target.open_price IS DISTINCT FROM EXCLUDED.open_price
                OR target.high_price IS DISTINCT FROM EXCLUDED.high_price
                OR target.low_price IS DISTINCT FROM EXCLUDED.low_price
                OR target.close_price IS DISTINCT FROM EXCLUDED.close_price
                OR target.volume IS DISTINCT FROM EXCLUDED.volume
        """)

        with engine.begin() as conn:
            conn.execute(query, records)

        logger.info(
            "Stock price ETL completed. Input rows: %s",
            len(records)
        )

    except Exception:
        logger.exception("Stock price ETL failed")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_stock_prices()