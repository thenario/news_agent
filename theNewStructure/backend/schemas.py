from pydantic import BaseModel, EmailStr
from typing import List, Dict, Any, Optional

# --- 注册输入 ---
class UserRegisterForm(BaseModel):
    username: str
    password: str
    email: EmailStr

# --- 登录输入 ---
class UserLoginForm(BaseModel):
    username: str
    password: str

# --- Token 响应 ---
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# --- 用户信息展示 ---
class UserInfoResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_active: bool

    class Config:
        from_attributes = True

# --- 核心流式对话请求 ---
class PureChatRequest(BaseModel):
    message: str
    history: List[Dict[str, Any]] = []  # 格式：[{"role": "user", "content": "..."}]