import httpx
from typing import Dict, Any, Optional
from app.config import settings
import logging
import traceback

logger = logging.getLogger(__name__)

class MT5Service:
    def __init__(self):
        self.base_url = settings.MT5_API_URL
        self.api_key = settings.MT5_API_KEY
        self.headers = {
            'x-api-key': self.api_key,
            'Content-Type': 'application/json'
        }
    
    async def add_balance(
        self, 
        login: str, 
        balance: float, 
        comment: str = "USDT20"
    ) -> Dict[str, Any]:
        """
        Add balance to MT5 trading account
        
        Args:
            login: Trading account number
            balance: Amount to add (in USDT)
            comment: Transaction comment (default: "USDT20")
        
        Returns:
            API response as dictionary
        """
        try:
            # Prepare request payload
            payload = {
                "login": int(login),
                "type": "2",  # Type 2 for balance addition
                "balance": balance,
                "comment": comment
            }
            
            url = f"{self.base_url}/api/v1/mt5-manager/1/user/balance"
            
            logger.info(f"[MT5] Sending request to: {url}")
            logger.info(f"[MT5] Payload: {payload}")
            logger.info(f"[MT5] Headers: {{'x-api-key': '***', 'Content-Type': 'application/json'}}")
            
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=self.headers
                )
                
                logger.info(f"[MT5] Response status: {response.status_code}")
                logger.info(f"[MT5] Response body: {response.text}")
                
                response.raise_for_status()
                result = response.json()
                
                logger.info(f"[MT5] Success! Parsed response: {result}")
                
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "data": result
                }
                
        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
            logger.error(f"[MT5] HTTP error: {error_msg}")
            logger.error(f"[MT5] Traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "status_code": e.response.status_code,
                "error": error_msg
            }
        except httpx.RequestError as e:
            error_msg = f"Request error: {str(e)}"
            logger.error(f"[MT5] Request error: {error_msg}")
            logger.error(f"[MT5] Traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(f"[MT5] Unexpected error: {error_msg}")
            logger.error(f"[MT5] Traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "error": error_msg
            }

mt5_service = MT5Service()
