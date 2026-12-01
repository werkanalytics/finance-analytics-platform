import sys
sys.path.append("/opt/airflow")
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime,timedelta
from etl.ticker import load_tickers
from etl.company import load_company
from etl.stock_prices import load_stock_prices
from etl.financials import load_financials
from etl.income_statement import load_income_statement
from etl.balance_sheet import load_balance_sheet
from etl.cash_flow import load_cash_flow
from etl.recommendations import load_recommendations
from etl.earnings_dates import load_earnings_dates
from etl.Twelve_Data_Jobs.crypto_currencies import load_crypto_currencies
from etl.Twelve_Data_Jobs.cryptocurrency_exchanges import load_crypto_currency_exchanges
from etl.Twelve_Data_Jobs.etfs import load_crypto_etfs
from etl.Twelve_Data_Jobs.exchanges import load_crypto_exchanges
from etl.Twelve_Data_Jobs.forex_pairs import load_forex_pairs
from etl.Twelve_Data_Jobs.stocks import load_stocks

default_args = {
    "retries":2,
    "retry_delay":timedelta(minutes=5),
}

with DAG(
    dag_id="finance_dwh",
    start_date=datetime(2026, 6, 28),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args = default_args,
) as dag:

    load_tickers_task = PythonOperator(
        task_id="load_tickers",
        python_callable=load_tickers
    )

    load_company_task = PythonOperator(
        task_id="load_company",
        python_callable=load_company
    )

    load_stock_prices_task = PythonOperator(
        task_id="load_stock_prices",
        python_callable=load_stock_prices
    )

    load_financials_task = PythonOperator(
        task_id="load_financials",
        python_callable=load_financials
    )

    load_income_statement_task = PythonOperator(
        task_id="load_income_statement",
        python_callable=load_income_statement
    )

    load_balance_sheet_task = PythonOperator(
        task_id="load_balance_sheet",
        python_callable=load_balance_sheet
    )

    load_cash_flow_task = PythonOperator(
        task_id="load_cash_flow",
        python_callable=load_cash_flow
    )

    load_recommendations_task = PythonOperator(
        task_id="load_recommendations",
        python_callable=load_recommendations
    )

    load_earnings_dates_task = PythonOperator(
        task_id="load_earnings_dates",
        python_callable=load_earnings_dates
    )
    
    load_crypto_currencies_task = PythonOperator(
        task_id = "load_crypto_currencies",
        python_callable = load_crypto_currencies
    )
    
    load_crypto_currency_exchanges_task = PythonOperator(
        task_id = "load_crypto_currency_exchanges",
        python_callable = load_crypto_currency_exchanges
    )
    
    load_crypto_etfs_task = PythonOperator(
        task_id = "load_crypto_etfs",
        python_callable = load_crypto_etfs
    )
    
    load_crypto_exchanges_task = PythonOperator(
        task_id = "load_crypto_exchanges",
        python_callable = load_crypto_exchanges
    )
    
    load_forex_pairs_task = PythonOperator(
        task_id = "load_forex_pairs",
        python_callable = load_forex_pairs
    )
    
    load_stocks_task = PythonOperator(
        task_id = "load_stocks",
        python_callable = load_stocks
    )
    

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command="cd /opt/airflow/finance_dwh && dbt build"
    )

    load_tickers_task >> [
        load_company_task,
        load_stock_prices_task,
        load_financials_task,
        load_income_statement_task,
        load_balance_sheet_task,
        load_cash_flow_task,
        load_recommendations_task,
        load_earnings_dates_task,
        load_crypto_currencies_task,
        load_crypto_currency_exchanges_task,
        load_crypto_exchanges_task,
        load_stocks_task,
        load_forex_pairs_task,
        load_crypto_etfs_task
    ] >> dbt_build