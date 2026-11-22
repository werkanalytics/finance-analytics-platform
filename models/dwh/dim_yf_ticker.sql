SELECT
    md5(upper(trim(ticker))) AS ticker_key,
    upper(trim(ticker)) AS ticker,
    category
FROM {{ ref('sdim_yf_ticker') }}