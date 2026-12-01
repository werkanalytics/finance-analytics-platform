import pandas as pd
import yfinance as yf
from sqlalchemy import text
from etl.database import get_engine
import logging

logger = logging.getLogger(__name__)


def validate_cash_flow(row: dict) -> bool:

    if not isinstance(row["ticker"], str) or not row["ticker"].strip():
        raise ValueError("Ticker cannot be empty")

    if not isinstance(row["metric_name"], str) or not row["metric_name"].strip():
        raise ValueError("Metric name cannot be empty")

    if pd.isna(row["report_date"]):
        raise ValueError("Report date cannot be empty")

    if pd.isna(row["metric_value"]):
        raise ValueError("Metric value cannot be empty")

    return True


def load_cash_flow():

    logger.info("Cash Flow ETL started")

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

        financial_rows = []
        failed_tickers = []

        for symbol in tickers:

            try:

                fin = yf.Ticker(symbol).cash_flow

                if fin.empty:
                    logger.warning("%s cash flow is empty", symbol)
                    continue

                fin = fin.reset_index()

                fin.rename(
                    columns={"index": "metric_name"},
                    inplace=True
                )

                fin = fin.melt(
                    id_vars=["metric_name"],
                    var_name="report_date",
                    value_name="metric_value"
                )

                fin["ticker"] = symbol

                fin["report_date"] = pd.to_datetime(
                    fin["report_date"]
                ).dt.date

                financial_rows.append(fin)

                logger.info("%s cash flow extracted", symbol)

            except Exception:

                failed_tickers.append(symbol)

                logger.exception(
                    "Failed to fetch cash flow for %s",
                    symbol
                )

        if failed_tickers:
            raise RuntimeError(
                f"Failed tickers: {failed_tickers}"
            )

        if not financial_rows:
            raise ValueError("No cash flow data found")

        financial_df = pd.concat(
            financial_rows,
            ignore_index=True
        )

        null_count = financial_df["metric_value"].isna().sum()

        financial_df = financial_df.dropna(
            subset=["metric_value"]
        )

        logger.info("Skipped NULL metrics: %s", null_count)

        records = financial_df.to_dict(orient="records")

        if not records:
            raise ValueError("No valid cash flow records")

        for row in records:
            validate_cash_flow(row)

        query = text("""
            INSERT INTO src.cash_flow AS target (
                ticker,
                metric_name,
                report_date,
                metric_value,
                created_date,
                updated_date,
                deleted_date,
                etl_date
            )
            VALUES (
                :ticker,
                :metric_name,
                :report_date,
                :metric_value,
                CURRENT_TIMESTAMP,
                NULL,
                NULL,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (ticker, metric_name, report_date)
            DO UPDATE SET
                metric_value = EXCLUDED.metric_value,
                updated_date = CURRENT_TIMESTAMP,
                etl_date = CURRENT_TIMESTAMP

            WHERE target.metric_value
                IS DISTINCT FROM EXCLUDED.metric_value
        """)

        with engine.begin() as conn:

            conn.execute(query, records)

        logger.info(
            "Cash Flow ETL completed. Input rows: %s",
            len(records)
        )

    except Exception:

        logger.exception("Cash Flow ETL failed")
        raise