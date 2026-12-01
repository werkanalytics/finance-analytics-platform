{{
    config(
        materialized='incremental',
        unique_key=['ticker_key', 'price_date'],
        incremental_strategy='delete+insert',
        indexes=[
            {'columns': ['ticker_key', 'price_date'], 'unique': True},
            {'columns': ['price_date']},
            {'columns': ['etl_date']}
        ]
    )
}}


select
    md5(p.ticker) as ticker_key,
    p.ticker,
    p.price_date,
    p.open_price,
    p.high_price,
    p.low_price,
    p.close_price,
    p.volume,
    p.created_date,
    p.updated_date,
    p.deleted_date,
    p.etl_date
from {{ ref('sfact_yf_stock_prices') }} p

{% if is_incremental() %}
where p.etl_date >=(
    select coalesce(max(etl_date))
    '1900-01-01'::timestamptz
    
    from {{this}}


)
{% endif %}

