"""学習記録アプリのブラウザ版(ローカルWebサーバー)。

起動するとブラウザが開く:
    uv run python src/study_log_web.py

記録はコマンドライン版 (study_log.py) と同じJSONファイルに保存される。
"""

import argparse
import json
import sys
import webbrowser
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from study_log import DEFAULT_PATH, StudyLog

HTML_PATH = Path(__file__).with_name("study_log.html")
RECORDS_PATH = "/api/records"


def parse_record(body: object) -> tuple[str, int, date | None, str]:
    """リクエストのJSONから (科目, 分, 日付, メモ) を取り出す。

    形式が正しくない場合は ValueError を送出する。
    """
    if not isinstance(body, dict):
        raise ValueError("リクエストの形式が正しくありません")
    try:
        minutes = int(body.get("minutes"))
    except (TypeError, ValueError):
        raise ValueError("学習時間は数値で入力してください") from None
    day_text = body.get("day") or None
    try:
        day = date.fromisoformat(day_text) if day_text else None
    except (TypeError, ValueError):
        raise ValueError("日付の形式が正しくありません") from None
    return str(body.get("subject") or ""), minutes, day, str(body.get("memo") or "")


def make_handler(data_path: Path) -> type[BaseHTTPRequestHandler]:
    """data_path に記録を保存するリクエストハンドラのクラスを作る。"""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/":
                self._send(HTTPStatus.OK, HTML_PATH.read_bytes(), "text/html; charset=utf-8")
            elif self.path == RECORDS_PATH:
                log = StudyLog.load(data_path)
                self._json(HTTPStatus.OK, [r.to_dict() for r in log.list()])
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "見つかりません"})

        def do_POST(self) -> None:
            if self.path != RECORDS_PATH:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "見つかりません"})
            # JSON以外を拒否することで、他のサイトから勝手に送信されるのを防ぐ
            if self.headers.get_content_type() != "application/json":
                return self._json(
                    HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "JSONで送信してください"}
                )
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "リクエストの形式が正しくありません"})
            log = StudyLog.load(data_path)
            try:
                subject, minutes, day, memo = parse_record(body)
                record = log.add(subject, minutes, day=day, memo=memo)
            except ValueError as e:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            log.save(data_path)
            self._json(HTTPStatus.CREATED, record.to_dict())

        def do_DELETE(self) -> None:
            prefix = RECORDS_PATH + "/"
            id_text = self.path.removeprefix(prefix)
            if not self.path.startswith(prefix) or not id_text.isdigit():
                return self._json(HTTPStatus.NOT_FOUND, {"error": "見つかりません"})
            log = StudyLog.load(data_path)
            try:
                record = log.delete(int(id_text))
            except KeyError as e:
                return self._json(HTTPStatus.NOT_FOUND, {"error": e.args[0]})
            log.save(data_path)
            self._json(HTTPStatus.OK, record.to_dict())

        def _json(self, status: HTTPStatus, data: object) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            """アクセスログは表示しない。"""

    return Handler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="学習記録アプリ(ブラウザ版)")
    parser.add_argument(
        "--file", type=Path, default=DEFAULT_PATH, help=f"保存先 (既定: {DEFAULT_PATH})"
    )
    parser.add_argument("--port", type=int, default=8000, help="ポート番号 (既定: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="ブラウザを自動で開かない")
    args = parser.parse_args(argv)

    try:
        # 127.0.0.1 で待ち受けるので、同じパソコンからしか開けない
        server = HTTPServer(("127.0.0.1", args.port), make_handler(args.file))
    except OSError:
        print(f"ポート {args.port} は使用中です。--port で別の番号を指定してください", file=sys.stderr)
        return 1

    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"{url} で起動しました(終了は Ctrl+C)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n終了しました")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
