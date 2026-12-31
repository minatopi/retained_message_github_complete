# MQTT Chat PRO - Retained Message を一時保管にする構成

## 動作
1. ブラウザはアカウント情報とメッセージを MQTT Retained Message に一時保存します。
2. GitHub Actions が5分ごとに Retained Message を読み込み、`data.json` に統合してコミットします。
3. GitHubへのコミットが成功した後だけ、回収した MQTT Retained Message を空 payload で削除します。
4. ブラウザは GitHub Raw の `data.json` から直近100件の履歴を読み込みます。

## 設定
`index.html` の `CONFIG.githubDataUrl` を実際のリポジトリに合わせて変更してください。

例:
`https://raw.githubusercontent.com/OWNER/REPO/main/data.json`

`OWNER`, `REPO`, `BRANCH` を実際の値に置換します。

GitHub リポジトリには次を配置します:
- `index.html`
- `data.json`
- `collect_retained.py`
- `clear_retained.py`
- `.github/workflows/collect-retained.yml`

GitHub Actions の `GITHUB_TOKEN` に Contents: Read and write 権限が必要です。
Settings → Actions → General → Workflow permissions で Read and write permissions を選択してください。

## 注意
- 現在のHTMLの「アカウント」は、ユーザー名・ユーザーIDの登録情報です。パスワード認証や本人確認はありません。
- MQTTの公開ブローカーと公開GitHubリポジトリを使う場合、チャット内容は第三者に見られる可能性があります。実運用では非公開ブローカー、認証、アクセス制御を設定してください。
- GitHub Actions のcronは指定時刻ぴったりの実行を保証しません。混雑時は遅れることがあります。
- 5分間隔で回収するため、GitHub保存までの間に同じトピックを上書きしないよう、メッセージIDごとに別トピックを使用しています。
- このサンプルはメッセージ履歴を各ルーム100件に制限します。アカウントはID単位で最新情報に更新します。
