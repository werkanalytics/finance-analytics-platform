import sys
sys.path.append("/opt/airflow")
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime,timedelta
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

    [
        load_crypto_currencies_task,
        load_crypto_currency_exchanges_task,
        load_crypto_exchanges_task,
        load_stocks_task,
        load_forex_pairs_task,
        load_crypto_etfs_task
    ] >> dbt_build