import sys
import uuid
from collections.abc import Generator
from datetime import timedelta, datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from dotenv import load_dotenv
from jose import jwt
from sqlalchemy.orm import Session


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.agent.deep_dive import DeepDiveAgent
from security import get_password_hash, verify_password
from db.sqlite.models import User, Base
from db.sqlite.connection import engine, SessionLocal

load_dotenv()

# 启动时自动创建表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pure Chat Test Server")


@app.get("/")
def root():
    return {"status": "ok", "message": "服务运行正常"}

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


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


class PureChatRequest(BaseModel):
    message: str
    history: list


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


# --- 用户注册 ---
@app.post("/api/register")
def register(form: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == form.username).first():
        return JSONResponse({"data": {"code": 400, "message": "用户名已存在"}})

    user = User(
        id=str(uuid.uuid4()),
        username=form.username,
        hashed_password=get_password_hash(form.password),
        email=f"{form.username}@placeholder.com",
        nickname=form.username,
    )
    db.add(user)
    db.commit()

    return JSONResponse({"data": {"code": 200, "message": "注册成功"}})


# --- 用户登录 ---
@app.post("/api/login")
def login(form: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_token({"sub": user.id})
    return JSONResponse({"data": {"token": token}, "message": "登录成功"})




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