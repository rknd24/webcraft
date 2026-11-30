# 006-テストはGitHub Actionsで自動で動かす

## 状況
テスト（pytest）は、手で実行しないと動かない。実行を忘れると、認証などで、既存の動きを壊したことに気づけない。

## 決定
- GitHub Actions で、`.github/workflows/test.yml` を動かす。
- 動かすタイミングは、main 向けの PR と、main への push。feature ブランチを push しただけでは、動かない。
- CI の上で、PostgreSQL（`postgres:18.6`、手元の `compose.yaml` と同じ）を、`services:` で起動し、test_db を用意する。
- 手順は、手元でテストを動かす手順と同じ：`pip install` → `alembic upgrade head` → `python -m pytest`。
- CI には `.env` がないので、`DATABASE_URL` と `TEST_DATABASE_URL` は、ワークフローの `env:` に書く。パスワードは、CI の使い捨てのコンテナ用なので、直接書く。
- `.github/workflows/` を変える push は、りくが自分の手で行う。AI が使うトークンには、`workflow` の権限を足さない。

## 理由とあきらめたこと
- PR のたびに、自動でテストが走れば、マージする前に、壊れていることに気づける。
- ワークフローのファイルは、GitHub 上でコードを動かせる、強い権限が要る。AI のトークンに、その権限を足すと、AI が CI のコードを書き換えられてしまう。変更の機会は少ないので、手で push する方を選んだ。
- あきらめたこと：
  - PR と main への push の両方で動かすので、1人で開発している間は、実質、同じ確認が2回動くことがある。実行時間の無料枠は、未確認。
  - CI のファイルを変えるたびに、自分の手で push する手間が増える。
- 確認できたこと：`python-version: "3.14"` は、実際に使えた。`pull_request` の `branches: [main]` で、PR に対して CI が動いた。
