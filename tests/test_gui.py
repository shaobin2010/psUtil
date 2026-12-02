"""GUI 里版本号展示的测试。

不测像素，只测"该出现的地方有没有出现"：标题、状态栏常驻标签、关于对话框。
"""

import pytest

pytest.importorskip("PyQt6", reason="GUI 测试需要 PyQt6")

from PyQt6 import QtWidgets  # noqa: E402

import gui  # noqa: E402
import version  # noqa: E402
from psUtil import psUtil  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app


@pytest.fixture
def win(qapp, tmp_path, monkeypatch):
    """真实的 PasswordManagerUI，但把数据库指到临时目录，不碰用户文件。"""
    db_path = tmp_path / "psUtil.db"
    monkeypatch.setattr(psUtil, "_get_db_path", classmethod(lambda cls: db_path))
    window = gui.PasswordManagerUI()
    window._test_db_path = db_path
    yield window
    window.close()


def test_window_title_has_version(win):
    assert win.windowTitle() == f"psUtil 密码管理 {version.get_version_string()}"


def test_status_bar_has_permanent_version_label(win):
    assert win.version_label.text() == version.get_version_string()


def test_version_label_not_covered_by_status_message(win):
    win.statusBar().showMessage("密码已复制到剪贴板", 5000)

    assert win.version_label.text() == version.get_version_string()
    assert win.statusBar().currentMessage() == "密码已复制到剪贴板"


def test_help_menu_has_about_entry(win):
    actions = [a.text().replace("&", "") for a in win.menuBar().actions()[0].menu().actions()]

    assert "关于 psUtil(A)" in actions


def test_about_dialog_shows_version_and_build_id(win):
    dialog = gui.AboutDialog(win)

    assert dialog.version_label.text() == f"版本 {version.__version__}"
    assert dialog.build_id_label.text() == version.get_build_id()
    labels = [label.text() for label in dialog.findChildren(QtWidgets.QLabel)]
    assert any("Python" in text and "PyQt" in text for text in labels)


def test_about_dialog_shows_db_path(win):
    dialog = gui.AboutDialog(win)

    assert dialog.db_path_label.text() == str(win._test_db_path)


def test_menu_bar_does_not_squeeze_content(win):
    """菜单栏在，窗口高度要相应加高，否则默认 150 会把内容压扁。"""
    assert win.menuBar().sizeHint().height() > 0
    assert win.height() >= 150 + win.menuBar().sizeHint().height()
