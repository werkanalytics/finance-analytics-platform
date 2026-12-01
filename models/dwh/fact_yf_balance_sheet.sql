{{
    config(
        materialized='incremental',
        unique_key=['ticker_key', 'report_date', 'metric_name'],
        incremental_strategy='delete+insert',
        indexes=[
            {
                'columns': ['ticker_key', 'report_date', 'metric_name'],
                'unique': True
            }
        ]
    )
}}

SELECT
    p.ticker_key,
    p.ticker,
    p.report_date,
    p.metric_name,
    p.metric_value,
    p.created_date,
    p.updated_date,
    p.deleted_date,
    p.etl_date
FROM {{ ref('sfact_yf_balance_sheet') }} p

{% if is_incremental() %}

WHERE p.etl_date >= (
    SELECT COALESCE(
        MAX(etl_date),
        '1900-01-01'::timestamptz
    )
    FROM {{ this }}
)

{% endif %}