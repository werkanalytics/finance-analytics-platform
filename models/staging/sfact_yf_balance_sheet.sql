{{ config(materialized='view') }}

SELECT
    md5(ticker) AS ticker_key,
    ticker,
    metric_name,
    report_date,
    metric_value,
    created_date,
    updated_date,
    deleted_date,
    etl_date
FROM {{ source('src', 'balance_sheet') }}
WHERE metric_value IS NOT NULL