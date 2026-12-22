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
    
