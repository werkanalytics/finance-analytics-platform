SELECT
 ID_CRY_STK_STOCKS
,DS_CRY_STK_SYMBOL
,name as DS_CRY_STK_NAME
,currency as DS_CRY_STK_CURRENCY
,exchange as DS_CRY_STK_EXCHANGE
,country as DS_CRY_STK_COUNTRY
,type as DS_CRY_STK_TYPE
FROM {{ref('sdim_cry_stocks')}}