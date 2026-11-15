SELECT
 md5(id::text) AS ID_CRY_CRYPTO_EXCH
,name AS DS_CRY_EXCHANGE_NAME
FROM {{source('src','cryptocurrency_exchanges')}}