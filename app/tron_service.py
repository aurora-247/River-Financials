import httpx
from typing import List, Dict, Any
from datetime import datetime

class TronService:
    def __init__(self):
        self.tronscan_url = "https://apilist.tronscanapi.com/api"
        self.trongrid_url = "https://api.trongrid.io"
    
    async def get_transactions(self, wallet_address: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch all token transfers using TronGrid API"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Get TRC20 token transfers from TronGrid
                response = await client.get(
                    f"{self.trongrid_url}/v1/accounts/{wallet_address}/transactions/trc20",
                    params={
                        "limit": limit,
                        "only_confirmed": True
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                transactions = []
                for tx in data.get("data", []):
                    token_info = tx.get("token_info", {})
                    
                    transactions.append({
                        "tx_hash": tx.get("transaction_id"),
                        "wallet_address": wallet_address,
                        "from_address": tx.get("from"),
                        "to_address": tx.get("to"),
                        "amount": tx.get("value"),
                        "token": token_info.get("symbol", "UNKNOWN"),
                        "timestamp": datetime.fromtimestamp(tx.get("block_timestamp", 0) / 1000)
                    })
                
                # Also get TRX transfers
                trx_response = await client.get(
                    f"{self.trongrid_url}/v1/accounts/{wallet_address}/transactions",
                    params={
                        "limit": limit,
                        "only_confirmed": True
                    }
                )
                
                if trx_response.status_code == 200:
                    trx_data = trx_response.json()
                    for tx in trx_data.get("data", []):
                        # Only get transfer transactions (type 1)
                        if tx.get("raw_data", {}).get("contract", [{}])[0].get("type") == "TransferContract":
                            contract = tx.get("raw_data", {}).get("contract", [{}])[0]
                            value = contract.get("parameter", {}).get("value", {})
                            
                            transactions.append({
                                "tx_hash": tx.get("txID"),
                                "wallet_address": wallet_address,
                                "from_address": value.get("owner_address"),
                                "to_address": value.get("to_address"),
                                "amount": str(value.get("amount", 0)),
                                "token": "TRX",
                                "timestamp": datetime.fromtimestamp(tx.get("block_timestamp", 0) / 1000)
                            })
                
                return transactions
            except Exception as e:
                print(f"Error fetching transfers from TronGrid: {e}")
                return []
    
    async def get_trc20_transactions(self, wallet_address: str, limit: int = 50) -> List[Dict[str, Any]]:
        """This is now redundant but kept for backward compatibility"""
        # Since get_transactions already gets TRC20, just return empty to avoid duplicates
        return []

tron_service = TronService()
