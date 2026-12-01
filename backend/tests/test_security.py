import pytest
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


