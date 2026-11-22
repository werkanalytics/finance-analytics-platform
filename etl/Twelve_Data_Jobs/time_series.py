import logging
import os
import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text
from etl.database import get_engine

load_dotenv()

logger = logging.getLogger(__name__)

class TwelveDataTimeSeriesClient:
    def __init__(self,api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com/"
        
    
    def get_time_series(self):
        logger.info("Time series ETL started")
        
        try:
            response = requests.get(
                url=f"api key{self.base_url}/time_series",
                headers={"Authorization":f"apikey {self.api_key}"},
                timeout=30
            )
            
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("status") == "error":
                raise RuntimeError(result.get("message","API hatası"))
            
            meta = result.get("meta",{})  
            values = result.get("values",[])
            
            if not values:
                raise ValueError("API returned empty dataset")   
            
            df = pd.DataFrame(values)    
            
            for key,value in meta.items():
                df[f"meta_{key}"] = value 
                
            engine = get_engine()
            
            
            
            with engine.begin as conn:
                df.to_sql(
                    name="price_history",
                    con=conn,
                    schema="src",
                    if_exists="append",
                    index=False
                )    
            
            

                
                
            logger.info("Price history raw load completed. Rows: %s",len(df))
            
        except requests.RequestException():
            logger.exception("HTTP request failed")
            
        except(ValueError,RuntimeError,KeyError):
            logger.exception("API response processing failed")
            
        except Exception:      
            logger.exception("ETFs ETL failed")
            raise    
        
def load_time_series():
    api_key = os.getenv("TWELVE_DATA_KEY")
    
    if not api_key:
        raise ValueError("API key not found")
    
    client = TwelveDataTimeSeriesClient(api_key=api_key)
    
    client.get_time_series()
    
            
           