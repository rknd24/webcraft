
def test_登録が成功すると201で小文字のメールが返る(client):
    res = client.post("/register",json={"user_name": "Taro", "mail_address": "Taro123@gmail.com", "password": "kusakusakusaTaro123"})
    assert res.status_code == 201
    assert res.json()["mail_address"] == "taro123@gmail.com"
    assert "hashed_password" not in res.json()

def test_同じメールで登録すると409(client):
    res = client.post("/register",json={"user_name": "Taro", "mail_address": "Taro123@gmail.com", "password": "kusakusakusaTaro123"})
    res = client.post("/register",json={"user_name": "Taro", "mail_address": "taro123@gmail.com", "password": "kusakusakusaTaro123"})
    assert res.status_code == 409

def test_パスワードの条件を満たさないと422(client):
    res = client.post("/register",json={"user_name": "Taro", "mail_address": "Taro123@gmail.com", "password": "Taro123"})
    assert res.status_code == 422    
