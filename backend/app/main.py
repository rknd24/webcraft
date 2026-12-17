from fastapi import FastAPI, HTTPException, Depends, Response, Cookie
from sqlalchemy import select, func
from app.models import User, Category, Question, Option, RefreshToken
from sqlalchemy.orm import Session
from app.database import get_db
from app.rules import validate_choices
from app.schemas import CategoryOut, QuestionOut, AnswerIn, AnswerOut, RegisterIn, RegisterOut, LoginIn, LoginOut
from app.security import make_hash_password, verify_password, create_access_token, create_refresh_token, create_hash_refresh_token, ACCESS_TOKEN_MINUTES, REFRESH_TOKEN_DAYS
from datetime import datetime, timedelta, timezone
from typing import Annotated

app = FastAPI()

SECONDS_IN_A_DAY = 86400
SECONDS_IN_A_MINUTE = 60

# 問題IDから問題文と選択肢を取り出す共通関数
def load_question_with_options(db, que_id):
    q = db.scalars(select(Question).where(Question.que_id == que_id, Question.is_deleted == False)).first()
    if q is None:
        return None
    options = db.scalars(select(Option).where(Option.que_id == que_id)).all()
    validate_choices([option.is_correct for option in options])
    return q, options


@app.post("/register", response_model=RegisterOut, status_code=201)
def register(body: RegisterIn, db: Session= Depends(get_db)):
    m = db.scalars(select(User).where(User.mail_address == body.mail_address)).first()
    if m is not None:
        raise HTTPException(status_code=409, detail="メールアドレスが存在しています")
    hash_password = make_hash_password(body.password)
    user = (User(user_name=body.user_name, mail_address=body.mail_address, hashed_password=hash_password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return RegisterOut(user_id=user.user_id, user_name=user.user_name, mail_address=user.mail_address)


@app.post("/login", response_model=LoginOut, status_code=200)
def login(body: LoginIn, response: Response, db: Session= Depends(get_db)):
    user = db.scalars(select(User).where(User.mail_address == body.mail_address)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="メールアドレスが違います")
    result = verify_password(body.password, user.hashed_password)
    if result == False:
        raise HTTPException(status_code=401, detail="パスワードが違います")
    access_token = create_access_token(user.user_id)
    refresh_token = create_refresh_token()
    hash_token = create_hash_refresh_token(refresh_token)
    new_refresh_token = (RefreshToken(user_id=user.user_id, hash_key=hash_token, expires_at=datetime.now(tz=timezone.utc).replace(tzinfo=None) + timedelta(days=REFRESH_TOKEN_DAYS)))
    db.add(new_refresh_token)
    db.commit()
    db.refresh(new_refresh_token)
    # secureは未定
    response.set_cookie(key="access_token_key", value=access_token, httponly=True, samesite="lax", max_age=ACCESS_TOKEN_MINUTES*SECONDS_IN_A_MINUTE) 
    response.set_cookie(key="refresh_token_key", value=refresh_token, httponly=True, samesite="lax", max_age=REFRESH_TOKEN_DAYS*SECONDS_IN_A_DAY)
    return LoginOut(user_id=user.user_id, user_name=user.user_name, mail_address=user.mail_address)


# アクセストークンの有効期限が切れた際に新しいものに更新する
@app.post("/update", status_code=204)
def update(response:Response, db: Session= Depends(get_db), refresh_token_key: Annotated[str | None, Cookie()] = None):
    if refresh_token_key is None:
        raise HTTPException(status_code=401, detail="Cookieが見つかりません")
    hash_refresh_token = create_hash_refresh_token(refresh_token_key)
    matched_refresh_token = db.scalars(select(RefreshToken).where(RefreshToken.hash_key == hash_refresh_token)).first()
    if matched_refresh_token is None:
        raise HTTPException(status_code=401, detail="不正なキーです")
    if matched_refresh_token.is_revoked == True:
        raise HTTPException(status_code=401, detail="不正なキーです")
    if matched_refresh_token.expires_at < datetime.now(tz=timezone.utc).replace(tzinfo=None):
        raise HTTPException(status_code=401, detail="不正なキーです")
    new_access_token = create_access_token(matched_refresh_token.user_id)
    response.set_cookie(key="access_token_key", value=new_access_token, httponly=True, samesite="lax", max_age=ACCESS_TOKEN_MINUTES*SECONDS_IN_A_MINUTE)
    return
    

@app.get("/categories",response_model=list[CategoryOut])
def get_categories(db: Session=Depends(get_db)):
    categories = db.scalars(select(Category)).all()
    if not categories:
        raise HTTPException(status_code=500, detail="カテゴリが登録されていません")
    return [{"category_id": category.category_id, "category_name": category.category_name} for category in categories]


@app.get("/questions/random",response_model=QuestionOut)
def get_random_question(category_id: int, db: Session= Depends(get_db)):
    q = db.scalars(select(Question).where(Question.category_id == category_id, Question.is_deleted == False).order_by(func.random()).limit(1)).first()
    if q is None:
        raise HTTPException(status_code=404, detail="問題が見つかりません")
    try:
        result = load_question_with_options(db, q.que_id)
    except ValueError:
        raise HTTPException(status_code=500, detail="データの不備")
    if result is None:
        raise HTTPException(status_code=404, detail="問題が見つかりません")
    q, options = result
    return {
        "que_id": q.que_id,
        "que_statement": q.que_statement,
        "options": [{"option_id": option.option_id, "option_text": option.option_text} for option in options]
    }



@app.get("/questions/{que_id}", response_model=QuestionOut)
def get_question(que_id: int, db: Session= Depends(get_db)):
    try:
        result = load_question_with_options(db, que_id)
    except ValueError:
        raise HTTPException(status_code=500, detail="データの不備")
    if result is None:
        raise HTTPException(status_code=404, detail="問題が見つかりません")
    q, options = result
    return {
        "que_id": q.que_id,
        "que_statement": q.que_statement,
        "options": [{"option_id": option.option_id, "option_text": option.option_text} for option in options ]
    }


@app.post("/questions/{que_id}/answers", response_model=AnswerOut)
def post_answer(que_id: int, body: AnswerIn, db: Session= Depends(get_db)):
    try:
        result = load_question_with_options(db, que_id)
    except ValueError:
        raise HTTPException(status_code=500, detail="データの不備")
    if result is None:
        raise HTTPException(status_code=404, detail="問題が見つかりません")
    q, options = result
    option_id_list = [option.option_id for option in options]
    if body.option_id not in option_id_list:
        raise HTTPException(status_code=422, detail="選択が不正です")
    correct = [option for option in options if option.is_correct][0]
    return {
        "is_correct": body.option_id == correct.option_id,
        "correct_option_id": correct.option_id,
        "que_explanation": q.que_explanation
    }
        
    
    




