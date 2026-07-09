import sys
import uuid
from datetime import timedelta, datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from dotenv import load_dotenv
from jose import jwt
from sqlalchemy.orm import Session

# 确保能找到 db/ 目录下的 sqlite 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "db"))

from src.agent.deep_dive import DeepDiveAgent
from security import get_password_hash, verify_password
from schemas import UserRegisterForm, UserLoginForm, TokenResponse, UserInfoResponse
from sqlite.models import User, Base
from sqlite.connection import engine, SessionLocal

load_dotenv()

# 启动时自动创建表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pure Chat Test Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

deep_dive_agent = DeepDiveAgent()

# JWT 配置（与 security.py 保持一致）
SECRET_KEY = "YOUR_SUPER_SECRET_KEY_CHANGE_ME"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7天
REFRESH_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30  # 30天


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_token(data: dict, expires_minutes: int) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# --- 用户注册 ---
@app.post("/api/auth/register", response_model=TokenResponse)
def register(form: UserRegisterForm, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == form.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    if db.query(User).filter(User.email == form.email).first():
        raise HTTPException(status_code=400, detail="邮箱已注册")

    user = User(
        id=str(uuid.uuid4()),
        username=form.username,
        hashed_password=get_password_hash(form.password),
        email=form.email,
        nickname=form.username,
    )
    db.add(user)
    db.commit()

    return TokenResponse(
        access_token=create_token({"sub": user.id}, ACCESS_TOKEN_EXPIRE_MINUTES),
        refresh_token=create_token({"sub": user.id}, REFRESH_TOKEN_EXPIRE_MINUTES),
    )


# --- 用户登录 ---
@app.post("/api/auth/login", response_model=TokenResponse)
def login(form: UserLoginForm, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    return TokenResponse(
        access_token=create_token({"sub": user.id}, ACCESS_TOKEN_EXPIRE_MINUTES),
        refresh_token=create_token({"sub": user.id}, REFRESH_TOKEN_EXPIRE_MINUTES),
    )


# --- 获取当前用户信息 ---
@app.get("/api/auth/me", response_model=UserInfoResponse)
def get_me(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/api/auth/login")), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
    except Exception:
        raise HTTPException(status_code=401, detail="无效的 Token")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


class PureChatRequest(BaseModel):
    message: str
    history: list

@app.post("/api/chat")
def chat_test(request: PureChatRequest):
    """
    纯粹的流式对话测试接口"""
    try:
        formatted_history = [{"role": msg.get("role"), "content": msg.get("content")} for msg in request.history]

        event_generator = deep_dive_agent.chat_pure(
            user_message=request.message,
            chat_history=formatted_history
        )
        return StreamingResponse(event_generator, media_type="text/event-stream")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)