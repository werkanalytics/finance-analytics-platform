 SELECT
 MD5(UPPER(TRIM(symbol))) AS ID_CRY_FX_PAIR
,symbol as DS_CRY_FX_PAIR_SYMBOL
,currency_group as DS_CRY_FX_CURRENCY_GROUP
,currency_base as DS_CRY_FX_CURRENCY_BASE
,currency_quote as DS_CRY_FX_CURRENCY_QUOTE
from {{source('src','forex_pairs')}}
