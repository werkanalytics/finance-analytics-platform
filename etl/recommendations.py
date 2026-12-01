import pandas as pd
import yfinance as yf
from sqlalchemy import text
from etl.database import get_engine
import logging

logger = logging.getLogger(__name__)


def validate_recommendations(row: dict) -> bool:

    if not isinstance(row["ticker"], str) or not row["ticker"].strip():
        raise ValueError("Ticker cannot be empty")

    if not isinstance(row["period"], str) or not row["period"].strip():
        raise ValueError("Period cannot be empty")

    for column in [
        "strong_buy",
        "buy",
        "hold",
        "sell",
        "strong_sell"
    ]:

        if pd.isna(row[column]):
            raise ValueError(f"{column} cannot be NULL")

        if row[column] < 0:
            raise ValueError(f"{column} cannot be negative")

        if row[column] % 1 != 0:
            raise ValueError(f"{column} must be an integer")

    return True


def load_recommendations():

    logger.info("Recommendations ETL started")

    try:

        engine = get_engine()

        tickers_src = pd.read_sql(
            """
            SELECT DISTINCT ticker
            FROM src.tickers
            WHERE ticker IS NOT NULL
            """,
            engine
        )

        tickers = tickers_src["ticker"].tolist()

        if not tickers:
            raise ValueError("No tickers found in src.tickers")

        recommendation_rows = []
        failed_tickers = []

        for symbol in tickers:

            try:

                rec = yf.Ticker(symbol).recommendations

                if rec is None or rec.empty:
                    logger.warning(
                        "%s recommendations is empty", symbol
                    )
                    continue

                rec = rec.copy()

                rec.columns = [
                    col.lower().replace(" ", "_")
                    for col in rec.columns
                ]

                rec.rename(
                    columns={
                        "strongbuy": "strong_buy",
                        "strongsell": "strong_sell"
                    },
                    inplace=True
                )

                rec["ticker"] = symbol

                rec = rec[
                    [
                        "ticker",
                        "period",
                        "strong_buy",
                        "buy",
                        "hold",
                        "sell",
                        "strong_sell"
                    ]
                ]

                recommendation_rows.append(rec)

                logger.info(
                    "%s recommendations extracted", symbol
                )

            except Exception:

                failed_tickers.append(symbol)

                logger.exception(
                    "Failed to fetch recommendations for %s",
                    symbol
                )

        if failed_tickers:
            raise RuntimeError(
                f"Failed tickers: {failed_tickers}"
            )

        if not recommendation_rows:
            raise ValueError("No recommendation data found")

        recommendations_df = pd.concat(
            recommendation_rows,
            ignore_index=True
        )

        records = recommendations_df.to_dict(
            orient="records"
        )

        for row in records:
            validate_recommendations(row)

        query = text("""
            INSERT INTO src.recommendations AS target (
                ticker,
                period,
                strong_buy,
                buy,
                hold,
                sell,
                strong_sell,
                created_date,
                updated_date,
                deleted_date,
                etl_date
            )
            VALUES (
                :ticker,
                :period,
                :strong_buy,
                :buy,
                :hold,
                :sell,
                :strong_sell,
                CURRENT_TIMESTAMP,
                NULL,
                NULL,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (ticker, period)
            DO UPDATE SET
                strong_buy = EXCLUDED.strong_buy,
                buy = EXCLUDED.buy,
                hold = EXCLUDED.hold,
                sell = EXCLUDED.sell,
                strong_sell = EXCLUDED.strong_sell,
                updated_date = CURRENT_TIMESTAMP,
                etl_date = CURRENT_TIMESTAMP

            WHERE
                target.strong_buy IS DISTINCT FROM EXCLUDED.strong_buy
                OR target.buy IS DISTINCT FROM EXCLUDED.buy
                OR target.hold IS DISTINCT FROM EXCLUDED.hold
                OR target.sell IS DISTINCT FROM EXCLUDED.sell
                OR target.strong_sell IS DISTINCT FROM EXCLUDED.strong_sell
        """)

        with engine.begin() as conn:

            conn.execute(query, records)

        logger.info(
            "Recommendations ETL completed. Input rows: %s",
            len(records)
        )

    except Exception:

        logger.exception("Recommendations ETL failed")
        raise