"""issue #3「添加密码」的测试：数据层查询 + 界面上的重名确认与校验。"""

import pytest

pytest.importorskip("PyQt6", reason="GUI 测试需要 PyQt6")

from PyQt6 import QtWidgets  # noqa: E402

import gui  # noqa: E402
from psUtil import psUtil  # noqa: E402

YES = QtWidgets.QMessageBox.StandardButton.Yes
NO = QtWidgets.QMessageBox.StandardButton.No


@pytest.fixture(scope="session")
def qapp():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "psUtil.db"
    monkeypatch.setattr(psUtil, "_get_db_path", classmethod(lambda cls: path))
    return path


@pytest.fixture
def win(qapp, db_path):
    window = gui.PasswordManagerUI()
    yield window
    window.close()


@pytest.fixture(autouse=True)
def no_dialogs(monkeypatch):
    """静音非确认弹窗，避免测试卡在模态对话框上。"""
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a, **k: None)
    monkeypatch.setattr(QtWidgets.QMessageBox, "critical", lambda *a, **k: None)
    monkeypatch.setattr(QtWidgets.QMessageBox, "information", lambda *a, **k: None)


def set_answer(monkeypatch, answer, seen=None):
    def fake_question(parent, title, message, buttons, *args, **kwargs):
        if seen is not None:
            seen.update(title=title, message=message)
        return answer

    monkeypatch.setattr(QtWidgets.QMessageBox, "question", fake_question)


def test_server_exists_on_empty_db(db_path):
    assert psUtil().server_exists("jenkins") is False


def test_server_exists_after_record(db_path):
    store = psUtil()
    store.record_password("jenkins", "pw12345678")

    assert store.server_exists("jenkins") is True
    assert store.server_exists("other") is False


def test_add_tab_exists_and_password_is_masked(win):
    tabs = win.findChild(QtWidgets.QTabWidget)

    assert tabs.count() == 3
    assert tabs.tabText(2) == "添加"
    assert win.add_pw_input.echoMode() == QtWidgets.QLineEdit.EchoMode.Password


def test_add_new_server_writes_record_and_clears_password(win, db_path):
    win.add_server_input.setText("jenkins")
    win.add_pw_input.setText("MyPassword123")

    win.add_password()

    lines = db_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("jenkins,MyPassword123,")
    assert win.ps.get_password("jenkins") == "MyPassword123"
    assert win.add_pw_input.text() == ""
    assert win.server_combo.currentText() == "jenkins"
    assert "已为服务器 'jenkins' 添加密码" in win.statusBar().currentMessage()


def test_add_existing_server_yes_appends_and_keeps_history(win, db_path, monkeypatch):
    win.ps.record_password("jenkins", "old-password")
    seen = {}
    set_answer(monkeypatch, YES, seen)

    win.add_server_input.setText("jenkins")
    win.add_pw_input.setText("new-password")
    win.add_password()

    lines = db_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert len([line for line in lines if line.startswith("jenkins,")]) == 2
    assert win.ps.get_password("jenkins") == "new-password"
    assert any("old-password" in line for line in lines)
    assert seen["title"] == "确认替换密码"
    assert "jenkins" in seen["message"] and "替换" in seen["message"]
    assert "old-password" not in seen["message"]
    assert win.add_pw_input.text() == ""


def test_add_existing_server_no_keeps_input_and_does_not_write(win, db_path, monkeypatch):
    win.ps.record_password("jenkins", "old-password")
    set_answer(monkeypatch, NO)

    win.add_server_input.setText("jenkins")
    win.add_pw_input.setText("new-password")
    win.add_password()

    lines = db_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert win.ps.get_password("jenkins") == "old-password"
    assert win.add_pw_input.text() == "new-password"
    assert win.statusBar().currentMessage() == "已取消，未添加"


@pytest.mark.parametrize(
    ("server", "password"),
    [
        ("", "pw12345678"),
        ("jenkins", ""),
        ("jen,kins", "pw12345678"),
        ("jenkins", "pw,12345678"),
    ],
)
def test_invalid_input_is_rejected(win, db_path, server, password):
    win.add_server_input.setText(server)
    win.add_pw_input.setText(password)

    win.add_password()

    assert not db_path.exists()
    assert win.add_pw_input.text() == password


@pytest.mark.parametrize("text", ["a,b", "a\nb", "a\rb"])
def test_forbidden_chars_detected(text):
    assert gui.PasswordManagerUI._has_forbidden_chars(text) is True


def test_normal_text_allowed():
    assert gui.PasswordManagerUI._has_forbidden_chars("jenkins") is False


def test_delete_confirm_no_keeps_records(win, db_path, monkeypatch):
    """确认框重构后，删除流程的「否」仍要不改动数据库。"""
    win.ps.record_password("jenkins", "pw12345678")
    win._load_servers(select_server="jenkins")
    set_answer(monkeypatch, NO)

    win.delete_server()

    assert win.ps.get_password("jenkins") == "pw12345678"
