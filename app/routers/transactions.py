from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.database import get_db
from app.models import User, Transaction, TransactionStatus, Wallet
from app.schemas import TransactionResponse, TransactionStatusUpdate, TransactionMarkSeen, TransactionMarkResolved
from app.auth import get_current_active_user
from app.tron_service import tron_service
from app.mt5_service import mt5_service
from app.config import settings
import json

router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.post("/scan/{wallet_id}", response_model=List[TransactionResponse])
async def scan_wallet(
    wallet_id: int,
    include_trc20: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Scan a registered wallet and store new transactions"""
    # Get the wallet from user's registered wallets
    wallet = db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == current_user.id
    ).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    if not wallet.is_active:
        raise HTTPException(status_code=400, detail="Wallet is inactive")
    
    transactions = await tron_service.get_transactions(wallet.address)
    
    if include_trc20:
        trc20_txs = await tron_service.get_trc20_transactions(wallet.address)
        transactions.extend(trc20_txs)
    
    # Remove duplicates by tx_hash
    seen_hashes = set()
    unique_transactions = []
    for tx_data in transactions:
        if tx_data["tx_hash"] and tx_data["tx_hash"] not in seen_hashes:
            seen_hashes.add(tx_data["tx_hash"])
            unique_transactions.append(tx_data)
    
    saved_transactions = []
    for tx_data in unique_transactions:
        existing_tx = db.query(Transaction).filter(
            Transaction.tx_hash == tx_data["tx_hash"]
        ).first()
        
        if not existing_tx:
            new_tx = Transaction(**tx_data)
            db.add(new_tx)
            saved_transactions.append(new_tx)
    
    # Update last scanned timestamp
    wallet.last_scanned_at = datetime.utcnow()
    
    db.commit()
    
    for tx in saved_transactions:
        db.refresh(tx)
    
    return saved_transactions

@router.post("/scan-all", response_model=dict)
async def scan_all_wallets(
    include_trc20: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Scan all active wallets for the current user"""
    wallets = db.query(Wallet).filter(
        Wallet.user_id == current_user.id,
        Wallet.is_active == True
    ).all()
    
    if not wallets:
        raise HTTPException(status_code=404, detail="No active wallets found")
    
    results = {}
    total_new_transactions = 0
    
    for wallet in wallets:
        transactions = await tron_service.get_transactions(wallet.address)
        
        if include_trc20:
            trc20_txs = await tron_service.get_trc20_transactions(wallet.address)
            transactions.extend(trc20_txs)
        
        # Remove duplicates by tx_hash
        seen_hashes = set()
        unique_transactions = []
        for tx_data in transactions:
            if tx_data["tx_hash"] and tx_data["tx_hash"] not in seen_hashes:
                seen_hashes.add(tx_data["tx_hash"])
                unique_transactions.append(tx_data)
        
        new_count = 0
        for tx_data in unique_transactions:
            existing_tx = db.query(Transaction).filter(
                Transaction.tx_hash == tx_data["tx_hash"]
            ).first()
            
            if not existing_tx:
                new_tx = Transaction(**tx_data)
                db.add(new_tx)
                new_count += 1
        
        wallet.last_scanned_at = datetime.utcnow()
        results[wallet.address] = {
            "wallet_id": wallet.id,
            "label": wallet.label,
            "new_transactions": new_count
        }
        total_new_transactions += new_count
    
    db.commit()
    
    return {
        "wallets_scanned": len(wallets),
        "total_new_transactions": total_new_transactions,
        "results": results
    }

@router.get("/", response_model=List[TransactionResponse])
def get_transactions(
    status: TransactionStatus = Query(None),
    wallet_address: str = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all transactions with optional filters"""
    query = db.query(Transaction)
    
    if status:
        query = query.filter(Transaction.status == status)
    if wallet_address:
        query = query.filter(Transaction.wallet_address == wallet_address)
    
    transactions = query.offset(skip).limit(limit).all()
    return transactions

@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific transaction"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@router.patch("/{transaction_id}/mark-seen", response_model=TransactionResponse)
async def mark_transaction_seen(
    transaction_id: int,
    data: TransactionMarkSeen,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Mark a transaction as seen with trading account number and comment"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Update transaction status
    transaction.status = TransactionStatus.SEEN
    transaction.seen_by_user_id = current_user.id
    transaction.seen_at = datetime.utcnow()
    transaction.trading_account_number = data.trading_account_number
    transaction.comment = data.comment
    
    # Calculate balance amount (convert from smallest unit to actual amount)
    amount_str = transaction.amount or "0"
    balance = float(amount_str) / 1000000  # Convert from smallest unit (6 decimals)
    
    print(f"[MT5] Processing transaction {transaction_id}")
    print(f"[MT5] Trading account: {data.trading_account_number}")
    print(f"[MT5] Balance: {balance}")
    print(f"[MT5] MT5_AUTO_SEND: {settings.MT5_AUTO_SEND}")
    print(f"[MT5] MT5_API_KEY set: {bool(settings.MT5_API_KEY)}")
    
    # Send to MT5 if enabled
    if settings.MT5_AUTO_SEND and settings.MT5_API_KEY:
        try:
            print(f"[MT5] Calling MT5 service...")
            mt5_result = await mt5_service.add_balance(
                login=data.trading_account_number,
                balance=balance,
                comment="USDT20"
            )
            
            print(f"[MT5] Result: {mt5_result}")
            
            transaction.mt5_sent = mt5_result.get("success", False)
            transaction.mt5_sent_at = datetime.utcnow()
            
            if mt5_result.get("success"):
                transaction.mt5_response = json.dumps(mt5_result.get("data"))
                print(f"[MT5] Success! Response: {transaction.mt5_response}")
            else:
                error_msg = mt5_result.get("error", "Unknown error")
                transaction.mt5_error = error_msg
                print(f"[MT5] Failed! Error: {error_msg}")
                
        except Exception as e:
            error_msg = f"Exception: {str(e)}"
            print(f"[MT5] Exception occurred: {error_msg}")
            transaction.mt5_sent = False
            transaction.mt5_error = error_msg
    else:
        print(f"[MT5] MT5 integration disabled or API key not set")
    
    db.commit()
    db.refresh(transaction)
    return transaction

@router.patch("/{transaction_id}/mark-resolved", response_model=TransactionResponse)
def mark_transaction_resolved(
    transaction_id: int,
    data: TransactionMarkResolved,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Mark a transaction as resolved with optional comment"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    if transaction.status == TransactionStatus.PENDING:
        raise HTTPException(
            status_code=400, 
            detail="Transaction must be marked as seen before resolving"
        )
    
    transaction.status = TransactionStatus.RESOLVED
    transaction.resolved_by_user_id = current_user.id
    transaction.resolved_at = datetime.utcnow()
    
    # Update comment if provided, otherwise keep existing
    if data.comment:
        if transaction.comment:
            transaction.comment = f"{transaction.comment}\n---\n{data.comment}"
        else:
            transaction.comment = data.comment
    
    db.commit()
    db.refresh(transaction)
    return transaction
