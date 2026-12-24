"""Todoリストを管理するモジュール。"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TodoItem:
    """Todoの1件分を表すデータクラス。"""

    id: int
    title: str
    done: bool = False
    category: str | None = None
    created_at: datetime = field(default_factory=datetime.now)


class TodoList:
    """Todoの追加・一覧表示・完了マーク・削除を行うクラス。"""

    def __init__(self) -> None:
        self._items: dict[int, TodoItem] = {}
        self._next_id = 1

    def add(self, title: str, category: str | None = None) -> TodoItem:
        """Todoを追加し、追加したTodoを返す。

        タイトルが空(空白のみを含む)の場合は ValueError を送出する。
        category が空(空白のみを含む)の場合はカテゴリなしとして扱う。
        """
        title = title.strip()
        if not title:
            raise ValueError("タイトルを入力してください")
        item = TodoItem(
            id=self._next_id,
            title=title,
            category=self._normalize_category(category),
        )
        self._items[item.id] = item
        self._next_id += 1
        return item

    def list(
        self, include_done: bool = True, category: str | None = None
    ) -> list[TodoItem]:
        """Todoの一覧をID順で返す。

        include_done が False の場合は未完了のTodoのみを返す。
        category を指定した場合はそのカテゴリのTodoのみを返す。
        """
        items = sorted(self._items.values(), key=lambda item: item.id)
        if not include_done:
            items = [item for item in items if not item.done]
        category = self._normalize_category(category)
        if category is not None:
            items = [item for item in items if item.category == category]
        return items

    def complete(self, todo_id: int) -> TodoItem:
        """指定したIDのTodoを完了にし、そのTodoを返す。

        IDが存在しない場合は KeyError を送出する。
        """
        item = self._get(todo_id)
        item.done = True
        return item

    def delete(self, todo_id: int) -> TodoItem:
        """指定したIDのTodoを削除し、削除したTodoを返す。

        IDが存在しない場合は KeyError を送出する。
        """
        self._get(todo_id)
        return self._items.pop(todo_id)

    def show(self) -> str:
        """一覧を表示用の文字列に整形して返す。"""
        if not self._items:
            return "Todoはありません"
        lines = []
        for item in self.list():
            mark = "[x]" if item.done else "[ ]"
            lines.append(f"{item.id}. {mark} {item.title}")
        return "\n".join(lines)

    def _get(self, todo_id: int) -> TodoItem:
        """IDからTodoを取得する。存在しない場合は KeyError を送出する。"""
        if todo_id not in self._items:
            raise KeyError(f"ID {todo_id} のTodoは存在しません")
        return self._items[todo_id]

    @staticmethod
    def _normalize_category(category: str | None) -> str | None:
        """カテゴリの前後の空白を除去する。空になった場合は None を返す。"""
        if category is None:
            return None
        return category.strip() or None

    def __len__(self) -> int:
        return len(self._items)

    def __str__(self) -> str:
        return self.show()
