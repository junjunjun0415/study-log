"""学習記録を管理するモジュール。

コマンドラインから使う例:
    python src/study_log.py add 英語 30 -m "単語100個"
    python src/study_log.py list
    python src/study_log.py summary --week
    python src/study_log.py delete 1
"""

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

DEFAULT_PATH = Path.home() / ".study_log.json"


@dataclass
class StudyRecord:
    """学習記録の1件分を表すデータクラス。"""

    id: int
    subject: str
    minutes: int
    day: date
    memo: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "subject": self.subject,
            "minutes": self.minutes,
            "day": self.day.isoformat(),
            "memo": self.memo,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StudyRecord":
        return cls(
            id=data["id"],
            subject=data["subject"],
            minutes=data["minutes"],
            day=date.fromisoformat(data["day"]),
            memo=data.get("memo", ""),
        )


class StudyLog:
    """学習記録の追加・一覧・削除・集計と、JSONファイルへの保存を行うクラス。"""

    def __init__(self) -> None:
        self._records: dict[int, StudyRecord] = {}
        self._next_id = 1

    def add(
        self, subject: str, minutes: int, day: date | None = None, memo: str = ""
    ) -> StudyRecord:
        """記録を追加し、追加した記録を返す。

        科目が空、または学習時間が1分未満の場合は ValueError を送出する。
        day を省略した場合は今日の日付になる。
        """
        subject = subject.strip()
        if not subject:
            raise ValueError("科目を入力してください")
        if minutes < 1:
            raise ValueError("学習時間は1分以上で入力してください")
        record = StudyRecord(
            id=self._next_id,
            subject=subject,
            minutes=minutes,
            day=day or date.today(),
            memo=memo.strip(),
        )
        self._records[record.id] = record
        self._next_id += 1
        return record

    def list(
        self, subject: str | None = None, since: date | None = None
    ) -> list[StudyRecord]:
        """記録を日付順(同じ日はID順)で返す。

        subject を指定するとその科目のみ、since を指定するとその日以降のみを返す。
        """
        records = sorted(self._records.values(), key=lambda r: (r.day, r.id))
        if subject and subject.strip():
            records = [r for r in records if r.subject == subject.strip()]
        if since is not None:
            records = [r for r in records if r.day >= since]
        return records

    def delete(self, record_id: int) -> StudyRecord:
        """指定したIDの記録を削除して返す。存在しない場合は KeyError を送出する。"""
        if record_id not in self._records:
            raise KeyError(f"ID {record_id} の記録は存在しません")
        return self._records.pop(record_id)

    def summary(self, since: date | None = None) -> dict[str, int]:
        """科目ごとの合計学習時間(分)を、多い順に返す。"""
        totals: dict[str, int] = {}
        for record in self.list(since=since):
            totals[record.subject] = totals.get(record.subject, 0) + record.minutes
        return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))

    def save(self, path: Path) -> None:
        """記録をJSONファイルに保存する。"""
        data = {
            "next_id": self._next_id,
            "records": [r.to_dict() for r in self.list()],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "StudyLog":
        """JSONファイルから記録を読み込む。ファイルがなければ空の記録を返す。"""
        log = cls()
        if not path.exists():
            return log
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("records", []):
            record = StudyRecord.from_dict(item)
            log._records[record.id] = record
        log._next_id = max(data.get("next_id", 1), max(log._records, default=0) + 1)
        return log

    def __len__(self) -> int:
        return len(self._records)


def format_minutes(minutes: int) -> str:
    """分を「1時間30分」のような表示用の文字列にする。"""
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours}時間{mins}分"
    if hours:
        return f"{hours}時間"
    return f"{mins}分"


def format_records(records: list[StudyRecord]) -> str:
    """記録の一覧を表示用の文字列にする。"""
    if not records:
        return "記録はありません"
    lines = []
    for r in records:
        memo = f"  {r.memo}" if r.memo else ""
        lines.append(f"{r.id:>3}. {r.day}  {r.subject}  {format_minutes(r.minutes)}{memo}")
    return "\n".join(lines)


def format_summary(totals: dict[str, int]) -> str:
    """科目別の合計を棒グラフ付きの文字列にする。"""
    if not totals:
        return "記録はありません"
    width = max(len(s) for s in totals)
    top = max(totals.values())
    lines = []
    for subject, minutes in totals.items():
        bar = "█" * max(1, round(minutes / top * 20))
        lines.append(f"{subject:<{width}}  {bar} {format_minutes(minutes)}")
    lines.append(f"合計: {format_minutes(sum(totals.values()))}")
    return "\n".join(lines)


def period_start(week: bool, month: bool, today: date | None = None) -> date | None:
    """--week なら今週の月曜日、--month なら今月1日、どちらもなければ None を返す。"""
    today = today or date.today()
    if week:
        return today - timedelta(days=today.weekday())
    if month:
        return today.replace(day=1)
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="学習記録アプリ")
    parser.add_argument(
        "--file", type=Path, default=DEFAULT_PATH, help=f"保存先 (既定: {DEFAULT_PATH})"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="記録を追加する")
    add.add_argument("subject", help="科目 (例: 英語)")
    add.add_argument("minutes", type=int, help="学習時間 (分)")
    add.add_argument("-m", "--memo", default="", help="メモ")
    add.add_argument("-d", "--date", type=date.fromisoformat, help="日付 YYYY-MM-DD (既定: 今日)")

    for name, help_text in [("list", "記録を一覧表示する"), ("summary", "科目別に集計する")]:
        p = sub.add_parser(name, help=help_text)
        group = p.add_mutually_exclusive_group()
        group.add_argument("--week", action="store_true", help="今週分のみ")
        group.add_argument("--month", action="store_true", help="今月分のみ")
        if name == "list":
            p.add_argument("-s", "--subject", help="科目で絞り込む")

    delete = sub.add_parser("delete", help="記録を削除する")
    delete.add_argument("id", type=int, help="削除する記録のID")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    log = StudyLog.load(args.file)
    try:
        if args.command == "add":
            record = log.add(args.subject, args.minutes, day=args.date, memo=args.memo)
            log.save(args.file)
            print(f"追加しました: {record.day} {record.subject} {format_minutes(record.minutes)}")
        elif args.command == "list":
            since = period_start(args.week, args.month)
            print(format_records(log.list(subject=args.subject, since=since)))
        elif args.command == "summary":
            print(format_summary(log.summary(since=period_start(args.week, args.month))))
        elif args.command == "delete":
            record = log.delete(args.id)
            log.save(args.file)
            print(f"削除しました: {record.day} {record.subject}")
    except (ValueError, KeyError) as e:
        print(f"エラー: {e.args[0]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
