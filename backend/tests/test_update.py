from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import RefreshToken

# 自分で書く観点は二つ
# Cookieがない場合　401でエラーハンドリング
# アクセストークンの更新成功　204

def test_Cookieが存在しない場合は401エラー(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.cookies.clear()
    res = client.post("/update")
    assert res.status_code == 401

def test_更新が成功する場合204で中身を確認する(client):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    login_res = client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    update_res = client.post("/update")
    cookies = update_res.headers.get_list("set-cookie")
    assert update_res.status_code == 204
    assert len(cookies) == 1
    assert "access_token_key" in cookies[0]
    assert "Max-Age=900" in cookies[0]


# ここから下は、AIが書いた観点（DBにない・期限切れ・削除済み）

def test_DBにないリフレッシュトークンだと401でCookieは渡さない(client):
    # ログインしていない。DBに存在しない、でたらめなトークンを、手でCookieに入れる（値は半角英数字）
    client.cookies.set("refresh_token_key", "dummy-value")
    res = client.post("/update")
    assert res.status_code == 401
    assert "set-cookie" not in res.headers


def test_期限切れのリフレッシュトークンだと401でCookieは渡さない(client, db_session):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    # DBに保存された行の期限を、1日前（UTCのnaive）に書き換える
    row = db_session.scalars(select(RefreshToken)).first()
    row.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
    db_session.commit()
    res = client.post("/update")
    assert res.status_code == 401
    assert "set-cookie" not in res.headers


def test_削除済みのリフレッシュトークンだと401でCookieは渡さない(client, db_session):
    client.post("/register", json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    client.post("/login", json={"mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    # DBに保存された行を、削除済み（is_revoked = True）に書き換える
    row = db_session.scalars(select(RefreshToken)).first()
    row.is_revoked = True
    db_session.commit()
    res = client.post("/update")
    assert res.status_code == 401
    assert "set-cookie" not in res.headers
    
