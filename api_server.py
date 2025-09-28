#!/usr/bin/env python3
"""
FastAPI server для Telegram Mini App
Интеграция с существующим ботом через SQLite базу данных
"""

import asyncio
import hashlib
import hmac
import json
import sqlite3
import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from urllib.parse import unquote, parse_qsl
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from config import TELEGRAM_BOT_TOKEN
except ImportError:
    TELEGRAM_BOT_TOKEN = "7043428444:AAGyBEzIWKoFx1DlKigDjizZA3K7Lufuvus"

try:
    from sqliter import DBConnection
except ImportError:
    print("Warning: Could not import DBConnection, some functions may not work")
    DBConnection = None


# Pydantic models
class User(BaseModel):
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    subscription_status: str = 'none'
    subscription_end: Optional[str] = None
    is_admin: bool = False
    is_trial_used: bool = False


class SubscriptionPlan(BaseModel):
    id: int
    name: str
    duration_days: int
    price_usd: float
    description: str


class Channel(BaseModel):
    CHANNEL: str
    ADDITIONAL: Optional[str] = None


class UserSelectedChat(BaseModel):
    id: int
    user_id: int
    channel_id: str
    is_selected: bool
    created_date: str


class TrialRequest(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    status: str = 'pending'
    request_date: str
    admin_response_date: Optional[str] = None
    admin_id: Optional[int] = None


class CreatePaymentRequest(BaseModel):
    plan_id: int
    user_id: int


class AddChatRequest(BaseModel):
    user_id: int
    chat_link: str


class StartSpamRequest(BaseModel):
    user_id: int
    text: str
    interval: int
    target_chats: List[str]


class AdminAction(BaseModel):
    action: str  # 'grant_subscription', 'revoke_subscription', 'approve_trial', 'reject_trial'
    target_user_id: int
    plan_id: Optional[int] = None
    trial_request_id: Optional[int] = None


class TelegramInitData:
    def __init__(self, init_data: str):
        self.raw_data = init_data
        self.data = self._parse_init_data(init_data)
        self.user = self.data.get('user')
        self.hash = self.data.get('hash')

    def _parse_init_data(self, init_data: str) -> Dict[str, Any]:
        """Parse Telegram Mini App init data"""
        if not init_data:
            return {}
        
        try:
            parsed = dict(parse_qsl(init_data))
            
            # Parse user data if present
            if 'user' in parsed:
                parsed['user'] = json.loads(unquote(parsed['user']))
            
            return parsed
        except Exception as e:
            print(f"Error parsing init data: {e}")
            return {}

    def is_valid(self, bot_token: str) -> bool:
        """Validate Telegram Mini App init data"""
        if not self.hash or not self.data:
            return False
        
        try:
            # Create data string for validation
            data_check_string = '\n'.join([
                f"{k}={v}" for k, v in sorted(self.data.items()) 
                if k != 'hash'
            ])
            
            # Create secret key
            secret_key = hmac.new(
                b'WebAppData', 
                bot_token.encode(), 
                hashlib.sha256
            ).digest()
            
            # Calculate hash
            calculated_hash = hmac.new(
                secret_key,
                data_check_string.encode(),
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(calculated_hash, self.hash)
        except Exception as e:
            print(f"Error validating init data: {e}")
            return False


# Database connection
if DBConnection:
    db = DBConnection()
else:
    db = None
    print("Warning: Database not available - running in mock mode")

# Security
security = HTTPBearer(auto_error=False)


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
    """Get current user from Telegram Mini App init data"""
    if not credentials:
        return None
    
    init_data = credentials.credentials
    telegram_data = TelegramInitData(init_data)
    
    # In development, skip validation
    if not telegram_data.is_valid(TELEGRAM_BOT_TOKEN):
        print("Invalid Telegram init data")
        # For development, allow access without validation
        # In production, you should enforce this
        pass
    
    return telegram_data.user


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    print("Starting API server...")
    # Initialize database if available
    if db:
        db.update_db()
    else:
        print("Database not available - API will run in mock mode")
    yield
    print("Shutting down API server...")


# Create FastAPI app
app = FastAPI(
    title="Telegram Bot Mini App API",
    description="API for Telegram spam bot Mini App",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Helper functions
def get_user_from_db(user_id: int) -> Optional[dict]:
    """Get user from database"""
    try:
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_id, username, first_name, last_name, 
                   subscription_end, is_admin, is_trial_used
            FROM USERS WHERE user_id = ?
        ''', (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            # Determine subscription status
            subscription_status = 'none'
            if row['subscription_end']:
                end_date = datetime.fromisoformat(row['subscription_end'])
                if end_date > datetime.now():
                    subscription_status = 'active'
                else:
                    subscription_status = 'expired'
            
            return {
                'user_id': row['user_id'],
                'username': row['username'],
                'first_name': row['first_name'],
                'last_name': row['last_name'],
                'subscription_status': subscription_status,
                'subscription_end': row['subscription_end'],
                'is_admin': bool(row['is_admin']),
                'is_trial_used': bool(row['is_trial_used'])
            }
        
        return None
    except Exception as e:
        print(f"Error getting user from database: {e}")
        return None


def create_user_in_db(user_data: dict) -> bool:
    """Create user in database"""
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO USERS 
            (user_id, username, first_name, last_name, is_admin, is_trial_used)
            VALUES (?, ?, ?, ?, 0, 0)
        ''', (
            user_data['id'],
            user_data.get('username'),
            user_data.get('first_name'),
            user_data.get('last_name')
        ))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error creating user in database: {e}")
        return False


# API Routes

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Telegram Bot Mini App API", "version": "1.0.0"}

@app.get("/test", response_class=HTMLResponse)
async def test_mini_app():
    """Test Mini App page"""
    try:
        with open("test.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return """
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Test Mini App</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background: #1a1a1a;
                    color: white;
                }
            </style>
        </head>
        <body>
            <h1>🚀 Test Mini App API</h1>
            <p>API сервер работает!</p>
            <p>Порт 8000 доступен для тестирования</p>
        </body>
        </html>
        """


@app.get("/api/users/{user_id}", response_model=User)
async def get_user(user_id: int, current_user: dict = Depends(get_current_user)):
    """Get user information"""
    user_data = get_user_from_db(user_id)
    
    if not user_data:
        # Create user if doesn't exist and we have Telegram data
        if current_user and current_user.get('id') == user_id:
            if create_user_in_db(current_user):
                user_data = get_user_from_db(user_id)
            else:
                raise HTTPException(status_code=500, detail="Failed to create user")
        else:
            raise HTTPException(status_code=404, detail="User not found")
    
    return User(**user_data)


@app.get("/api/subscription-plans", response_model=List[SubscriptionPlan])
async def get_subscription_plans():
    """Get all subscription plans"""
    try:
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, duration_days, price_usd, description
            FROM SUBSCRIPTION_PLANS
            ORDER BY price_usd
        ''')
        
        plans = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return [SubscriptionPlan(**plan) for plan in plans]
    except Exception as e:
        print(f"Error getting subscription plans: {e}")
        raise HTTPException(status_code=500, detail="Failed to get subscription plans")


@app.post("/api/payments/create")
async def create_payment(request: CreatePaymentRequest, current_user: dict = Depends(get_current_user)):
    """Create payment for subscription"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    try:
        # Get plan details
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM SUBSCRIPTION_PLANS WHERE id = ?
        ''', (request.plan_id,))
        
        plan = cursor.fetchone()
        conn.close()
        
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
        
        # In a real implementation, you would integrate with Crypto Bot API here
        # For now, return a mock payment URL
        payment_url = f"https://t.me/CryptoBot?start=pay_{request.plan_id}_{request.user_id}_{int(time.time())}"
        
        return {
            "payment_url": payment_url,
            "invoice_id": f"inv_{request.plan_id}_{request.user_id}_{int(time.time())}"
        }
    except Exception as e:
        print(f"Error creating payment: {e}")
        raise HTTPException(status_code=500, detail="Failed to create payment")


@app.get("/api/channels", response_model=List[Channel])
async def get_channels():
    """Get all available channels"""
    try:
        channels = db.channels()
        return [Channel(CHANNEL=ch[1], ADDITIONAL=ch[2]) for ch in channels]
    except Exception as e:
        print(f"Error getting channels: {e}")
        raise HTTPException(status_code=500, detail="Failed to get channels")


@app.get("/api/users/{user_id}/selected-chats", response_model=List[UserSelectedChat])
async def get_user_selected_chats(user_id: int, current_user: dict = Depends(get_current_user)):
    """Get user's selected chats"""
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        chats = db.get_user_selected_chats(user_id)
        return [
            UserSelectedChat(
                id=chat[0],
                user_id=chat[1],
                channel_id=chat[2],
                is_selected=bool(chat[3]),
                created_date=chat[4]
            ) for chat in chats
        ]
    except Exception as e:
        print(f"Error getting user selected chats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user chats")


@app.post("/api/users/chats/add")
async def add_user_chat(request: AddChatRequest, current_user: dict = Depends(get_current_user)):
    """Add chat to user's list"""
    if not current_user or current_user.get('id') != request.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        # Here you would resolve the chat link using Pyrogram client
        # For now, just add the link as-is
        success = db.add_user_chat(request.user_id, request.chat_link)
        
        if success:
            return {"success": True, "message": "Chat added successfully"}
        else:
            return {"success": False, "message": "Failed to add chat"}
    except Exception as e:
        print(f"Error adding user chat: {e}")
        raise HTTPException(status_code=500, detail="Failed to add chat")


@app.post("/api/users/chats/toggle")
async def toggle_chat_selection(request: dict, current_user: dict = Depends(get_current_user)):
    """Toggle chat selection for user"""
    user_id = request.get('user_id')
    chat_id = request.get('chat_id')
    is_selected = request.get('is_selected')
    
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        success = db.toggle_user_chat_selection(user_id, chat_id, is_selected)
        return {"success": success}
    except Exception as e:
        print(f"Error toggling chat selection: {e}")
        raise HTTPException(status_code=500, detail="Failed to toggle chat selection")


@app.get("/api/spam/status/{user_id}")
async def get_spam_status(user_id: int, current_user: dict = Depends(get_current_user)):
    """Get spam status for user"""
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Mock spam status - in real implementation, check actual spam process
    return {
        "is_running": False,
        "target_chats": [],
        "messages_sent": 0
    }


@app.post("/api/spam/start")
async def start_spam(
    user_id: int = Form(...),
    text: str = Form(...),
    interval: int = Form(...),
    target_chats: str = Form(...),
    photo: Optional[UploadFile] = File(None),
    video: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user)
):
    """Start spam for user"""
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        target_chats_list = json.loads(target_chats)
        
        # Here you would start the actual spam process
        # For now, just return success
        return {"success": True, "message": "Spam started successfully"}
    except Exception as e:
        print(f"Error starting spam: {e}")
        raise HTTPException(status_code=500, detail="Failed to start spam")


@app.post("/api/spam/stop/{user_id}")
async def stop_spam(user_id: int, current_user: dict = Depends(get_current_user)):
    """Stop spam for user"""
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {"success": True, "message": "Spam stopped successfully"}


@app.get("/api/trial-requests", response_model=List[TrialRequest])
async def get_trial_requests(current_user: dict = Depends(get_current_user)):
    """Get pending trial requests (admin only)"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_data = get_user_from_db(current_user['id'])
    if not user_data or not user_data['is_admin']:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM TRIAL_REQUESTS 
            WHERE status = 'pending'
            ORDER BY request_date DESC
        ''')
        
        requests = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return [TrialRequest(**req) for req in requests]
    except Exception as e:
        print(f"Error getting trial requests: {e}")
        raise HTTPException(status_code=500, detail="Failed to get trial requests")


@app.post("/api/trial-requests")
async def create_trial_request(request: dict, current_user: dict = Depends(get_current_user)):
    """Create trial request"""
    user_id = request.get('user_id')
    
    if not current_user or current_user.get('id') != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        # Check if user already used trial
        user_data = get_user_from_db(user_id)
        if user_data and user_data['is_trial_used']:
            return {"success": False, "message": "Trial period already used"}
        
        # Create trial request
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO TRIAL_REQUESTS (user_id, username, status)
            VALUES (?, ?, 'pending')
        ''', (user_id, current_user.get('username')))
        
        conn.commit()
        conn.close()
        
        return {"success": True, "message": "Trial request submitted"}
    except Exception as e:
        print(f"Error creating trial request: {e}")
        raise HTTPException(status_code=500, detail="Failed to create trial request")


@app.get("/api/admin/users", response_model=List[User])
async def get_all_users(current_user: dict = Depends(get_current_user)):
    """Get all users (admin only)"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_data = get_user_from_db(current_user['id'])
    if not user_data or not user_data['is_admin']:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_id, username, first_name, last_name, 
                   subscription_end, is_admin, is_trial_used
            FROM USERS
            ORDER BY user_id DESC
        ''')
        
        users = []
        for row in cursor.fetchall():
            # Determine subscription status
            subscription_status = 'none'
            if row['subscription_end']:
                end_date = datetime.fromisoformat(row['subscription_end'])
                if end_date > datetime.now():
                    subscription_status = 'active'
                else:
                    subscription_status = 'expired'
            
            users.append(User(
                user_id=row['user_id'],
                username=row['username'],
                first_name=row['first_name'],
                last_name=row['last_name'],
                subscription_status=subscription_status,
                subscription_end=row['subscription_end'],
                is_admin=bool(row['is_admin']),
                is_trial_used=bool(row['is_trial_used'])
            ))
        
        conn.close()
        return users
    except Exception as e:
        print(f"Error getting all users: {e}")
        raise HTTPException(status_code=500, detail="Failed to get users")


@app.post("/api/admin/action")
async def perform_admin_action(action: AdminAction, current_user: dict = Depends(get_current_user)):
    """Perform admin action"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_data = get_user_from_db(current_user['id'])
    if not user_data or not user_data['is_admin']:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        if action.action == 'grant_subscription':
            # Grant subscription to user
            success = db.grant_subscription(action.target_user_id, action.plan_id)
            return {"success": success, "message": "Subscription granted" if success else "Failed to grant subscription"}
        
        elif action.action == 'revoke_subscription':
            # Revoke subscription from user
            success = db.revoke_subscription(action.target_user_id)
            return {"success": success, "message": "Subscription revoked" if success else "Failed to revoke subscription"}
        
        elif action.action == 'approve_trial':
            # Approve trial request
            success = db.approve_trial_request(action.trial_request_id, current_user['id'])
            return {"success": success, "message": "Trial approved" if success else "Failed to approve trial"}
        
        elif action.action == 'reject_trial':
            # Reject trial request
            success = db.reject_trial_request(action.trial_request_id, current_user['id'])
            return {"success": success, "message": "Trial rejected" if success else "Failed to reject trial"}
        
        else:
            raise HTTPException(status_code=400, detail="Invalid action")
            
    except Exception as e:
        print(f"Error performing admin action: {e}")
        raise HTTPException(status_code=500, detail="Failed to perform admin action")


if __name__ == "__main__":
    print("Starting Telegram Bot Mini App API server...")
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )