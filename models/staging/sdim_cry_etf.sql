 SELECT
  MD5(LOWER(TRIM(name))) AS ID_CRY_CRYPTO_ETF
,symbol as DS_CRY_ETF_SYMBOL
,currency as DS_CRY_ETF_CURRENCY
,exchange as DS_CRY_ETF_EXCHANGE
,mic_code as DS_CRY_ETF_MIC_CODE
,country  as DS_CRY_ETF_COUNTRY
,figi_code as DS_CRY_ETF_FIGI_CODE
,cfi_code as DS_CRY_ETF_CFI_CODE
,isin as DS_CRY_ETF_ISIN
,cusip as DS_CRY_ETF_CUSIP
FROM {{source('src','etfs')}}
