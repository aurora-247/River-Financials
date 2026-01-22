from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    SEEN = "seen"
    RESOLVED = "resolved"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    wallets = relationship("Wallet", back_populates="user")

class Wallet(Base):
    __tablename__ = "wallets"
    
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True, nullable=False)
    label = Column(String, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    last_scanned_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="wallets")

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    tx_hash = Column(String, unique=True, index=True, nullable=False)
    wallet_address = Column(String, index=True, nullable=False)
    from_address = Column(String)
    to_address = Column(String)
    amount = Column(String)
    token = Column(String)
    timestamp = Column(DateTime)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.PENDING)
    seen_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    seen_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    trading_account_number = Column(String, nullable=True)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # MT5 Integration fields
    mt5_sent = Column(Boolean, default=False)
    mt5_response = Column(Text, nullable=True)
    mt5_sent_at = Column(DateTime, nullable=True)
    mt5_error = Column(Text, nullable=True)
    
    seen_by = relationship("User", foreign_keys=[seen_by_user_id])
    resolved_by = relationship("User", foreign_keys=[resolved_by_user_id])
