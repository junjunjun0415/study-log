# study-log

学習時間を記録する小さなアプリです。ブラウザでもターミナルでも使えます。Python の標準ライブラリだけで動きます。

## 静的サイト版(GitHub Pages)

`docs/index.html` は HTML / CSS / JavaScript だけで動く版です。Python もサーバーも要らず、ファイルをブラウザで開くだけで使えます。GitHub Pages で公開することもできます。

- 記録はブラウザの localStorage に保存されます。別のブラウザや端末には引き継がれません。
- 「ファイルに書き出す」で JSON に保存できます。形式は Python 版の `~/.study_log.json` と同じなので、書き出したファイルは `--file` で Python 版でも使えます。逆に、Python 版のファイルを「ファイルから読み込む」で取り込むこともできます。

GitHub Pages で公開するには、リポジトリの Settings → Pages で「Deploy from a branch」を選び、ブランチを `main`、フォルダを `/docs` にします。

## ブラウザで使う(Python 版)

```bash
uv run python src/study_log_web.py
```

ブラウザで http://127.0.0.1:8000/ が開きます(終了は Ctrl+C)。8000 番が使用中なら `--port 8080` のように別の番号を指定してください。

- 科目・学習時間・日付・メモを記録する
- 今日・今週・今月の学習時間と、何日連続で学習しているかを見る
- 科目別の合計を棒グラフで見る(今週・今月・すべて)
- 履歴を科目で絞り込む・削除する

## ターミナルで使う

```bash
uv run python src/study_log.py add 英語 30 -m "単語100個"   # 記録する(日付は今日)
uv run python src/study_log.py add 数学 90 -d 2026-12-22     # 日付を指定して記録する
uv run python src/study_log.py list --week                   # 今週の記録の一覧(-s 英語 で科目を絞る)
uv run python src/study_log.py summary --month               # 今月の科目別の合計
uv run python src/study_log.py delete 3                      # IDを指定して削除
```

## データの保存先

記録は `~/.study_log.json` に保存されます。ブラウザ版とターミナル版は同じファイルを使うので、どちらで記録しても両方に反映されます。別のファイルを使うときは `--file パス` を付けてください。

## テスト

```bash
uv run pytest
```

## ファイル構成

| ファイル | 内容 |
| --- | --- |
| `docs/index.html` | 静的サイト版(GitHub Pages 用) |
| `src/study_log.py` | 記録の管理とターミナル版 |
| `src/study_log_web.py` | ブラウザ版のサーバー |
| `src/study_log.html` | ブラウザ版の画面 |
| `src/todo.py` | Todoリストのモジュール |
| `tests/` | テスト |
