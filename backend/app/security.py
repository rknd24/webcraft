from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
import jwt
import hashlib
import secrets

load_dotenv()
SECRET_KEY = os.environ["JWT_SECRET_KEY"]

ph = PasswordHasher()
ACCESS_TOKEN_MINUTES = 15
REFRESH_TOKEN_DAYS = 7

def make_hash_password(password):
    hashed_password = ph.hash(password)
    return hashed_password

def verify_password(password, hashed_password):
    try:
        return ph.verify(hashed_password, password)
    except VerifyMismatchError:
        return False

def create_access_token(user_id):
    access_token = jwt.encode({"sub": str(user_id), "exp": datetime.now(tz=timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES) }, SECRET_KEY, algorithm="HS256")
    return access_token

def create_refresh_token():
    refresh_token = secrets.token_urlsafe(32)
    return refresh_token

def create_hash_refresh_token(token):
    hash_refresh_token = hashlib.sha256(token.encode()).hexdigest()
    return hash_refresh_token

def verify_access_token(access_token):
    result = jwt.decode(access_token, SECRET_KEY, algorithms=["HS256"])
    user_id = int(result["sub"])
    return user_id


    