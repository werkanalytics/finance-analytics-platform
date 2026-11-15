
SELECT
    MD5(LOWER(TRIM(name))) AS ID_CRY_EXCHANGE,
    name AS DS_CRY_EXCHANGE_NAME,
    code AS DS_CRY_EXCHANGE_CODE,
    country AS DS_CRY_EXCHANGE_COUNTRY,
    timezone AS DS_CRY_EXCHANGE_TIMEZONE
FROM {{ source('src', 'exchanges') }}
