"""Authentication module for Optima CRM"""
import os
import bcrypt
import jwt
import uuid
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, HTTPException, Request, Response, Depends
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional

JWT_ALGORITHM = "HS256"

def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
        "type": "access"
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "refresh"
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


# ==================== MODELS ====================

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    role: str = "user"  # admin or user
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str = "user"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class ChangePasswordRequest(BaseModel):
    user_id: Optional[str] = None  # If admin changing another user's password
    new_password: str
    current_password: Optional[str] = None  # Required if user changing own password

class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None


# ==================== AUTH DEPENDENCIES ====================

async def get_current_user(request: Request):
    """Get current authenticated user from cookie or Authorization header"""
    from server import db  # Import here to avoid circular import
    
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        if isinstance(user.get('created_at'), str):
            user['created_at'] = datetime.fromisoformat(user['created_at'])
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def require_admin(current_user: dict = Depends(get_current_user)):
    """Require admin role"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


# ==================== ADMIN SEEDING ====================

async def seed_admin(db):
    """Seed the admin user on startup"""
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@optimacrm.com").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    
    existing = await db.users.find_one({"email": admin_email})
    
    if existing is None:
        admin_user = {
            "id": str(uuid.uuid4()),
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "name": "Admin",
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(admin_user)
        return True
    else:
        # Update password if it changed in env
        if not verify_password(admin_password, existing["password_hash"]):
            await db.users.update_one(
                {"email": admin_email},
                {"$set": {"password_hash": hash_password(admin_password)}}
            )
        return False


# ==================== AUTH ROUTER ====================

def create_auth_router(db):
    router = APIRouter(prefix="/api/auth")
    
    @router.post("/login")
    async def login(request: LoginRequest, response: Response):
        email = request.email.lower()
        user = await db.users.find_one({"email": email})
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not verify_password(request.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        access_token = create_access_token(user["id"], user["email"])
        refresh_token = create_refresh_token(user["id"])
        
        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=True,
            samesite="none",
            max_age=86400,
            path="/"
        )
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite="none",
            max_age=604800,
            path="/"
        )
        
        user_response = {k: v for k, v in user.items() if k not in ("password_hash", "_id")}
        if isinstance(user_response.get('created_at'), str):
            pass  # Keep as string
        else:
            user_response['created_at'] = user_response['created_at'].isoformat()
        
        return {"user": user_response, "access_token": access_token}
    
    @router.post("/logout")
    async def logout(response: Response):
        response.delete_cookie(key="access_token", path="/", samesite="none", secure=True)
        response.delete_cookie(key="refresh_token", path="/", samesite="none", secure=True)
        return {"status": "success", "message": "Logged out"}
    
    @router.get("/me")
    async def get_me(current_user: dict = Depends(get_current_user)):
        return current_user
    
    @router.post("/refresh")
    async def refresh_token_endpoint(request: Request, response: Response):
        token = request.cookies.get("refresh_token")
        if not token:
            raise HTTPException(status_code=401, detail="No refresh token")
        
        try:
            payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Invalid token type")
            
            user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
            if not user:
                raise HTTPException(status_code=401, detail="User not found")
            
            access_token = create_access_token(user["id"], user["email"])
            response.set_cookie(
                key="access_token",
                value=access_token,
                httponly=True,
                secure=True,
                samesite="none",
                max_age=86400,
                path="/"
            )
            return {"status": "success"}
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Refresh token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    # ==================== USER MANAGEMENT (Admin Only) ====================
    
    @router.post("/users", dependencies=[Depends(require_admin)])
    async def create_user(user_data: UserCreate):
        email = user_data.email.lower()
        existing = await db.users.find_one({"email": email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already exists")
        
        new_user = {
            "id": str(uuid.uuid4()),
            "email": email,
            "password_hash": hash_password(user_data.password),
            "name": user_data.name,
            "role": user_data.role,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(new_user)
        
        return {k: v for k, v in new_user.items() if k not in ("password_hash", "_id")}
    
    @router.get("/users", dependencies=[Depends(require_admin)])
    async def list_users():
        users = await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(1000)
        return users
    
    @router.put("/users/{user_id}", dependencies=[Depends(require_admin)])
    async def update_user(user_id: str, update: UpdateUserRequest):
        update_data = {k: v for k, v in update.model_dump().items() if v is not None}
        if 'email' in update_data:
            update_data['email'] = update_data['email'].lower()
            # Check uniqueness
            existing = await db.users.find_one({"email": update_data['email'], "id": {"$ne": user_id}})
            if existing:
                raise HTTPException(status_code=400, detail="Email already exists")
        
        result = await db.users.update_one(
            {"id": user_id},
            {"$set": update_data}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
        return user
    
    @router.post("/users/{user_id}/change-password", dependencies=[Depends(require_admin)])
    async def change_user_password(user_id: str, request: ChangePasswordRequest):
        result = await db.users.update_one(
            {"id": user_id},
            {"$set": {"password_hash": hash_password(request.new_password)}}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        return {"status": "success", "message": "Password updated"}
    
    @router.delete("/users/{user_id}", dependencies=[Depends(require_admin)])
    async def delete_user(user_id: str, current_user: dict = Depends(require_admin)):
        if user_id == current_user["id"]:
            raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
        result = await db.users.delete_one({"id": user_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        return {"status": "success", "message": "User deleted"}
    
    return router
