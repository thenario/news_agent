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
from jose import jwt, JWTError
from sqlalchemy.orm import Session


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.agent.deep_dive import DeepDiveAgent
from src.agent.graph import stream_graph, run_graph
from security import get_password_hash, verify_password, create_access_token, oauth2_scheme, SECRET_KEY, ALGORITHM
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


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    print("前端传过来的原始token:", token)
    credentials_exception = HTTPException(
        status_code=401,
        detail="无法验证身份",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"verify_exp": True}
        )
        print("解析出payload:", payload)
        user_id: str = payload.get("sub")
        print("解析user_id:", user_id)
        if user_id is None:
            raise credentials_exception
    except JWTError as e:
        print("JWT解析失败原因:", str(e))
        raise credentials_exception
    user = db.query(User).filter(User.id == user_id).first()
    print("查询到用户:", user)
    if user is None or not user.is_active:
        raise credentials_exception
    return user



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

    token = create_access_token({"sub": user.id})
    return JSONResponse({"data": {"token": token}, "message": "登录成功"})




@app.post("/api/logout")
def logout(user: User = Depends(get_current_user)):
    return JSONResponse({"data": {"code": 200, "message": "登出成功"}})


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


# ---- Deep Dive Graph 流式接口 ----

class DeepDiveRequest(BaseModel):
    query: str
    max_iterations: int = 3



#下面这两个路由是怎么配合的
#流式输出是怎么实现的
#所以我的deepdive文件里面的chat那些还需要吗
@app.post("/api/deep-dive")
def deep_dive(request: DeepDiveRequest):
    try:
        event_generator = stream_graph(
            query=request.query,
            max_iterations=request.max_iterations,
        )
        return StreamingResponse(
            event_generator,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/deep-dive/sync")
def deep_dive_sync(request: DeepDiveRequest):

    try:
        result = run_graph(
            query=request.query,
            max_iterations=request.max_iterations,
        )
        return JSONResponse({
            "data": {
                "final_response": result.get("final_response"),
                "articles_count": len(result.get("articles", [])),
                "iteration": result.get("iteration"),
                "evaluation": result.get("evaluation"),
            }
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)