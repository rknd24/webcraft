from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import RefreshToken
from app.security import create_hash_refresh_token, verify_access_token


def test_ログイン成功で200と小文字のメールが返りトークンは本文に入らない(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    # 大文字を混ぜたメールでも、小文字で登録したユーザーとしてログインできる
    res = client.post("/login", json={"mail_address": "Taro123@Gmail.com", "password": "kusakusakusaTaro123"})
    assert res.status_code == 200
    assert res.json()["mail_address"] == "taro123@gmail.com"
    # トークンは本文に入れない（JavaScriptから読めてしまうため）
    assert "access_token" not in res.json()
    assert "refresh_token" not in res.json()


def test_ログイン成功でCookieが2つ付きHttpOnlyとSameSiteLaxになる(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    cookies = res.headers.get_list("set-cookie")
    assert len(cookies) == 2
    for cookie in cookies:
        assert "httponly" in cookie.lower()
        assert "samesite=lax" in cookie.lower()


def test_Cookieのアクセストークンは本物のJWTでuser_idが入っている(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    access_token = res.cookies["access_token_key"]
    assert verify_access_token(access_token) == res.json()["user_id"]


def test_DBにはリフレッシュトークンのハッシュが保存される(client, db_session):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    refresh_token = res.cookies["refresh_token_key"]
    row = db_session.scalars(select(RefreshToken)).first()
    assert row.hash_key == create_hash_refresh_token(refresh_token)
    assert row.hash_key != refresh_token


def test_保存されたリフレッシュトークンはまだ無効になっていない(client, db_session):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    row = db_session.scalars(select(RefreshToken)).first()
    assert row.is_revoked is False


def test_保存された期限はおよそ7日後(client, db_session):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    row = db_session.scalars(select(RefreshToken)).first()
    # expires_at は「UTCのnaive」で持つ約束なので、いまの時刻も同じ形にして引く
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    assert timedelta(days=6) < row.expires_at - now < timedelta(days=8)


def test_パスワードが違うと401でCookieは渡さない(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "wrong-password-0123456"})
    assert res.status_code == 401
    assert "set-cookie" not in res.headers


def test_登録されていないメールだと401でCookieは渡さない(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/login", json={"mail_address": "nobody@gmail.com", "password": "kusakusakusaTaro123"})
    assert res.status_code == 401
    assert "set-cookie" not in res.headers
