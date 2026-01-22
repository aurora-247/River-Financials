# Tron Wallet Scanner API

FastAPI application for scanning Tron wallet transactions with user management and transaction status tracking.

## Features

- User authentication (register/login with JWT tokens)
- Scan Tron wallet addresses for transactions
- Support for both TRX and TRC20 token transactions
- Transaction status management (pending → seen → resolved)
- User-based transaction tracking

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file:
```bash
cp .env.example .env
```

3. Update `.env` with your settings:
   - Generate a secure SECRET_KEY using: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

4. Run the application:
```bash
uvicorn app.main:app --reload
```

5. Access the API documentation at: http://localhost:8000/docs

## API Endpoints

### Authentication
- `POST /auth/register` - Register a new user
- `POST /auth/login` - Login and get access token

### Transactions
- `POST /transactions/scan/{wallet_address}` - Scan a wallet for transactions
- `GET /transactions/` - Get all transactions (with filters)
- `GET /transactions/{transaction_id}` - Get specific transaction
- `PATCH /transactions/{transaction_id}/mark-seen` - Mark transaction as seen
- `PATCH /transactions/{transaction_id}/mark-resolved` - Mark transaction as resolved

## Workflow

1. Register a user account
2. Login to get an access token
3. Scan a Tron wallet address to fetch transactions
4. View pending transactions
5. Mark transactions as "seen" when reviewed
6. Mark transactions as "resolved" when handled

## Transaction Status Flow

```
PENDING → SEEN → RESOLVED
```

- **PENDING**: Newly scanned transaction
- **SEEN**: User has reviewed the transaction
- **RESOLVED**: User has completed handling the transaction
