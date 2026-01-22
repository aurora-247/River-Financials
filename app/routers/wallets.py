from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, Wallet
from app.schemas import WalletCreate, WalletUpdate, WalletResponse
from app.auth import get_current_active_user

router = APIRouter(prefix="/wallets", tags=["Wallets"])

@router.post("/", response_model=WalletResponse, status_code=status.HTTP_201_CREATED)
def add_wallet(
    wallet: WalletCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Add a new wallet to monitor"""
    # Check if wallet already exists for this user
    existing_wallet = db.query(Wallet).filter(
        Wallet.address == wallet.address,
        Wallet.user_id == current_user.id
    ).first()
    
    if existing_wallet:
        raise HTTPException(
            status_code=400,
            detail="Wallet already added to your account"
        )
    
    new_wallet = Wallet(
        address=wallet.address,
        label=wallet.label,
        user_id=current_user.id
    )
    db.add(new_wallet)
    db.commit()
    db.refresh(new_wallet)
    return new_wallet

@router.get("/", response_model=List[WalletResponse])
def get_wallets(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all wallets for the current user"""
    query = db.query(Wallet).filter(Wallet.user_id == current_user.id)
    
    if active_only:
        query = query.filter(Wallet.is_active == True)
    
    wallets = query.order_by(Wallet.created_at.desc()).all()
    return wallets

@router.get("/{wallet_id}", response_model=WalletResponse)
def get_wallet(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific wallet"""
    wallet = db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == current_user.id
    ).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    return wallet

@router.patch("/{wallet_id}", response_model=WalletResponse)
def update_wallet(
    wallet_id: int,
    wallet_update: WalletUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update wallet details (label or active status)"""
    wallet = db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == current_user.id
    ).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    if wallet_update.label is not None:
        wallet.label = wallet_update.label
    if wallet_update.is_active is not None:
        wallet.is_active = wallet_update.is_active
    
    db.commit()
    db.refresh(wallet)
    return wallet

@router.delete("/{wallet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_wallet(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a wallet"""
    wallet = db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == current_user.id
    ).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    db.delete(wallet)
    db.commit()
    return None
