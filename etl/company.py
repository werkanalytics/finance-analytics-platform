import pandas as pd
import yfinance as yf
from sqlalchemy import text
from etl.database import get_engine
import logging

logger = logging.getLogger(__name__)


def validate_company(row: dict) -> bool:

    if not isinstance(row["ticker"], str) or not row["ticker"].strip():
        raise ValueError("Ticker not found")

    if not isinstance(row["company_name"], str) or not row["company_name"].strip():
        raise ValueError("Company name not found")

    return True


def load_company():

    logger.info("Company ETL started")

    try:

        engine = get_engine()

        tickers_df = pd.read_sql(
            """
            SELECT DISTINCT ticker
            FROM src.tickers
            WHERE ticker IS NOT NULL
            """,
            engine
        )

        tickers = tickers_df["ticker"].tolist()

        if not tickers:
            raise ValueError("No tickers found in src.tickers")

        company_rows = []
        failed_tickers = []

        for symbol in tickers:

            try:

                info = yf.Ticker(symbol).info

                row = {
                    "ticker": symbol,
                    "company_name": info.get("longName"),
                    "sector": info.get("sector"),
                    "industry": info.get("industry"),
                    "country": info.get("country"),
                    "city": info.get("city"),
                    "exchange": info.get("exchange"),
                    "currency": info.get("currency"),
                    "website": info.get("website"),
                    "employee_count": info.get("fullTimeEmployees")
                }

                validate_company(row)

                company_rows.append(row)

                logger.info(
                    "%s company data extracted", symbol
                )

            except Exception:

                failed_tickers.append(symbol)

                logger.exception(
                    "Failed to fetch company data for %s",
                    symbol
                )

        if failed_tickers:
            raise RuntimeError(
                f"Failed tickers: {failed_tickers}"
            )

        if not company_rows:
            raise ValueError(
                "No company data returned from yfinance"
            )

        query = text("""
            INSERT INTO src.company AS target (
                ticker,
                company_name,
                sector,
                industry,
                country,
                city,
                exchange,
                currency,
                website,
                employee_count,
                created_date,
                updated_date,
                deleted_date,
                etl_date
            )
            VALUES (
                :ticker,
                :company_name,
                :sector,
                :industry,
                :country,
                :city,
                :exchange,
                :currency,
                :website,
                :employee_count,
                CURRENT_TIMESTAMP,
                NULL,
                NULL,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (ticker)
            DO UPDATE SET
                company_name = EXCLUDED.company_name,
                sector = EXCLUDED.sector,
                industry = EXCLUDED.industry,
                country = EXCLUDED.country,
                city = EXCLUDED.city,
                exchange = EXCLUDED.exchange,
                currency = EXCLUDED.currency,
                website = EXCLUDED.website,
                employee_count = EXCLUDED.employee_count,
                updated_date = CURRENT_TIMESTAMP,
                etl_date = CURRENT_TIMESTAMP

            WHERE
                target.company_name IS DISTINCT FROM EXCLUDED.company_name
                OR target.sector IS DISTINCT FROM EXCLUDED.sector
                OR target.industry IS DISTINCT FROM EXCLUDED.industry
                OR target.country IS DISTINCT FROM EXCLUDED.country
                OR target.city IS DISTINCT FROM EXCLUDED.city
                OR target.exchange IS DISTINCT FROM EXCLUDED.exchange
                OR target.currency IS DISTINCT FROM EXCLUDED.currency
                OR target.website IS DISTINCT FROM EXCLUDED.website
                OR target.employee_count IS DISTINCT FROM EXCLUDED.employee_count
        """)

        with engine.begin() as conn:

            conn.execute(query, company_rows)

        logger.info(
            "Company ETL completed. Input rows: %s",
            len(company_rows)
        )

    except Exception:

        logger.exception("Company ETL failed")
        raise