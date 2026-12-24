"""todo モジュールのテスト。"""

from todo import TodoList


def test_add_with_category():
    todos = TodoList()
    item = todos.add("資料作成", category="仕事")
    assert item.category == "仕事"


def test_add_without_category():
    todos = TodoList()
    item = todos.add("散歩")
    assert item.category is None


def test_add_normalizes_category():
    todos = TodoList()
    assert todos.add("a", category="  ").category is None
    assert todos.add("b", category=" 仕事 ").category == "仕事"


def test_list_filters_by_category():
    todos = TodoList()
    todos.add("資料作成", category="仕事")
    todos.add("散歩", category="プライベート")
    todos.add("会議", category="仕事")
    todos.add("昼寝")
    assert [item.title for item in todos.list(category="仕事")] == ["資料作成", "会議"]
    assert [item.title for item in todos.list(category=" 仕事 ")] == ["資料作成", "会議"]


def test_list_filters_by_category_and_done():
    todos = TodoList()
    first = todos.add("資料作成", category="仕事")
    todos.add("会議", category="仕事")
    todos.add("散歩", category="プライベート")
    todos.complete(first.id)
    items = todos.list(include_done=False, category="仕事")
    assert [item.title for item in items] == ["会議"]


def test_list_unknown_category_returns_empty():
    todos = TodoList()
    todos.add("資料作成", category="仕事")
    assert todos.list(category="買い物") == []


def test_list_and_show_unchanged_without_category():
    todos = TodoList()
    todos.add("資料作成", category="仕事")
    second = todos.add("散歩")
    todos.complete(second.id)
    assert [item.id for item in todos.list()] == [1, 2]
    assert [item.id for item in todos.list(category="")] == [1, 2]
    assert todos.show() == "1. [ ] 資料作成\n2. [x] 散歩"
