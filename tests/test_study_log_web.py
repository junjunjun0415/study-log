"""study_log_web モジュールのテスト。実際にサーバーを起動してHTTPで確かめる。"""

import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from study_log import StudyLog
from study_log_web import make_handler

# 環境のプロキシ設定に影響されないようにする
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@pytest.fixture
def server(tmp_path):
    path = tmp_path / "log.json"
    httpd = HTTPServer(("127.0.0.1", 0), make_handler(path))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}", path
    httpd.shutdown()
    httpd.server_close()


def request(method, url, body=None, content_type="application/json"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with opener.open(req) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_index_returns_html(server):
    base, _ = server
    status, body = request("GET", base + "/")
    assert status == 200
    assert "<title>学習記録</title>" in body.decode()


def test_add_and_list_shares_file_with_cli(server):
    base, path = server
    status, body = request(
        "POST", base + "/api/records",
        {"subject": "英語", "minutes": 30, "day": "2026-12-24", "memo": "単語"},
    )
    assert status == 201
    assert json.loads(body)["id"] == 1

    status, body = request("GET", base + "/api/records")
    assert status == 200
    assert json.loads(body) == [
        {"id": 1, "subject": "英語", "minutes": 30, "day": "2026-12-24", "memo": "単語"}
    ]
    # コマンドライン版と同じファイルに保存されている
    assert StudyLog.load(path).summary() == {"英語": 30}


@pytest.mark.parametrize(
    "body, message",
    [
        ({"subject": "", "minutes": 30}, "科目を入力してください"),
        ({"subject": "英語", "minutes": "abc"}, "学習時間は数値で入力してください"),
        ({"subject": "英語", "minutes": 0}, "学習時間は1分以上で入力してください"),
        ({"subject": "英語", "minutes": 30, "day": "12/24"}, "日付の形式が正しくありません"),
        ([1, 2], "リクエストの形式が正しくありません"),
    ],
)
def test_add_rejects_invalid_input(server, body, message):
    base, path = server
    status, res = request("POST", base + "/api/records", body)
    assert status == 400
    assert json.loads(res)["error"] == message
    assert not path.exists()


def test_add_requires_json_content_type(server):
    base, _ = server
    status, _ = request(
        "POST", base + "/api/records", {"subject": "英語", "minutes": 30}, content_type="text/plain"
    )
    assert status == 415


def test_delete(server):
    base, path = server
    request("POST", base + "/api/records", {"subject": "英語", "minutes": 30})
    status, _ = request("DELETE", base + "/api/records/1")
    assert status == 200
    assert len(StudyLog.load(path)) == 0

    status, body = request("DELETE", base + "/api/records/1")
    assert status == 404
    assert "存在しません" in json.loads(body)["error"]


@pytest.mark.parametrize("method, path", [("GET", "/nope"), ("DELETE", "/api/records/abc")])
def test_unknown_path_returns_404(server, method, path):
    base, _ = server
    status, _ = request(method, base + path)
    assert status == 404
