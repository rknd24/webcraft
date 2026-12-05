import pytest
import jwt
from datetime import datetime, timedelta, timezone
from app.security import SECRET_KEY, create_access_token, verify_access_token
from argon2.exceptions import InvalidHashError
from app.security import make_hash_password, verify_password

def test_正しいパスワードはTrue():
    password = "Taro123"
    hashed_password = make_hash_password(password)
    result = verify_password(password, hashed_password)
    assert result == True

def test_違うパスワードはFalse():
    password = "Taro123"
    false_password = "Hanako321"
    hashed_password = make_hash_password(password)
    result = verify_password(false_password, hashed_password)
    assert result == False

def test_壊れたハッシュは例外が出る():
    with pytest.raises(InvalidHashError):
        verify_password("Taro123", "not-a-hash")

def test_アクセストークンを作って確かめるとuser_idが返ってくる():
    access_token = create_access_token(user_id=5)
    result = verify_access_token(access_token)
    assert result == 5

def test_期限切れのトークンは例外が出る():
    access_token = jwt.encode({"sub": str(5), "exp": datetime.now(tz=timezone.utc) - timedelta(minutes=10)}, SECRET_KEY, algorithm="HS256")
    with pytest.raises(jwt.ExpiredSignatureError):
        verify_access_token(access_token)

def test_別の鍵で署名したトークンは例外が出る():
    FALSE_KEY = "test-false-secret-key-do-not-use-in-production-0123456789"
    access_token = jwt.encode({"sub": str(5), "exp": datetime.now(tz=timezone.utc) + timedelta(minutes=15) }, FALSE_KEY, algorithm="HS256")
    with pytest.raises(jwt.InvalidSignatureError):
        verify_access_token(access_token)







