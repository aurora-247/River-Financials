from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from app.models import TransactionStatus

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserBasic(BaseModel):
    id: int
    username: str
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class WalletCreate(BaseModel):
    address: str
    label: Optional[str] = None

class WalletUpdate(BaseModel):
    label: Optional[str] = None
    is_active: Optional[bool] = None

class WalletResponse(BaseModel):
    id: int
    address: str
    label: Optional[str] = None
    user_id: int
    is_active: bool
    last_scanned_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class TransactionBase(BaseModel):
    tx_hash: str
    wallet_address: str
    from_address: Optional[str] = None
    to_address: Optional[str] = None
    amount: Optional[str] = None
    token: Optional[str] = None
    timestamp: Optional[datetime] = None

class TransactionResponse(TransactionBase):
    id: int
    status: TransactionStatus
    seen_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    seen_by_user_id: Optional[int] = None
    resolved_by_user_id: Optional[int] = None
    seen_by: Optional[UserBasic] = None
    resolved_by: Optional[UserBasic] = None
    trading_account_number: Optional[str] = None
    comment: Optional[str] = None
    mt5_sent: Optional[bool] = False
    mt5_response: Optional[str] = None
    mt5_sent_at: Optional[datetime] = None
    mt5_error: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class TransactionStatusUpdate(BaseModel):
    status: TransactionStatus

class TransactionMarkSeen(BaseModel):
    trading_account_number: str
    comment: Optional[str] = None

class TransactionMarkResolved(BaseModel):
    comment: Optional[str] = None
