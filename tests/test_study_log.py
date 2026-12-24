"""study_log モジュールのテスト。"""

from datetime import date

import pytest

from study_log import StudyLog, format_minutes, format_summary, main, period_start


def test_add_defaults_to_today_and_strips():
    log = StudyLog()
    record = log.add(" 英語 ", 30, memo=" 単語 ")
    assert record.subject == "英語"
    assert record.memo == "単語"
    assert record.day == date.today()
    assert record.id == 1


@pytest.mark.parametrize("subject, minutes", [("  ", 30), ("英語", 0), ("英語", -5)])
def test_add_rejects_invalid_input(subject, minutes):
    with pytest.raises(ValueError):
        StudyLog().add(subject, minutes)


def test_list_sorted_by_date_and_filtered():
    log = StudyLog()
    log.add("数学", 60, day=date(2026, 12, 20))
    log.add("英語", 30, day=date(2026, 12, 18))
    log.add("英語", 45, day=date(2026, 12, 22))
    assert [r.day.day for r in log.list()] == [18, 20, 22]
    assert [r.minutes for r in log.list(subject="英語")] == [30, 45]
    assert [r.subject for r in log.list(since=date(2026, 12, 20))] == ["数学", "英語"]


def test_delete():
    log = StudyLog()
    record = log.add("英語", 30)
    assert log.delete(record.id) == record
    assert len(log) == 0
    with pytest.raises(KeyError):
        log.delete(record.id)


def test_summary_totals_by_subject_desc():
    log = StudyLog()
    log.add("英語", 30)
    log.add("数学", 50)
    log.add("英語", 40)
    assert log.summary() == {"英語": 70, "数学": 50}


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "log.json"
    log = StudyLog()
    log.add("英語", 30, day=date(2026, 12, 1), memo="単語")
    second = log.add("数学", 20)
    log.delete(second.id)
    log.save(path)

    loaded = StudyLog.load(path)
    assert [r.to_dict() for r in loaded.list()] == [r.to_dict() for r in log.list()]
    # 削除したIDは再利用しない
    assert loaded.add("国語", 10).id == 3


def test_load_missing_file_returns_empty(tmp_path):
    assert len(StudyLog.load(tmp_path / "none.json")) == 0


def test_format_minutes():
    assert format_minutes(45) == "45分"
    assert format_minutes(60) == "1時間"
    assert format_minutes(95) == "1時間35分"


def test_format_summary():
    assert format_summary({}) == "記録はありません"
    assert format_summary({"英語": 90}).endswith("合計: 1時間30分")


def test_period_start():
    thursday = date(2026, 12, 24)
    assert period_start(week=True, month=False, today=thursday) == date(2026, 12, 21)
    assert period_start(week=False, month=True, today=thursday) == date(2026, 12, 1)
    assert period_start(week=False, month=False, today=thursday) is None


def test_cli_flow(tmp_path, capsys):
    path = str(tmp_path / "log.json")
    assert main(["--file", path, "add", "英語", "30", "-m", "単語"]) == 0
    assert main(["--file", path, "add", "数学", "90"]) == 0
    capsys.readouterr()

    main(["--file", path, "list"])
    out = capsys.readouterr().out
    assert "英語  30分  単語" in out and "数学  1時間30分" in out

    main(["--file", path, "summary"])
    assert "合計: 2時間" in capsys.readouterr().out

    assert main(["--file", path, "delete", "9"]) == 1
    assert "存在しません" in capsys.readouterr().err
