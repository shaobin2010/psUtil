import sys
from pathlib import Path

try:
    from PyQt6 import QtWidgets, QtCore, QtGui
    PYQT_VERSION = 6
except Exception:
    try:
        from PyQt5 import QtWidgets, QtCore, QtGui
        PYQT_VERSION = 5
    except Exception:
        raise ImportError("需要安装 PyQt6 或 PyQt5 (pip install PyQt6 或 pip install PyQt5)")

from psUtil import psUtil
from version import __version__, get_build_id, get_version_string

# PyQt6 把枚举挪进了 Qt.WindowType 之类的命名空间，PyQt5 还直接在 Qt 上挂着
_Win = getattr(QtCore.Qt, "WindowType", QtCore.Qt)
_Align = getattr(QtCore.Qt, "AlignmentFlag", QtCore.Qt)
_TextFlag = getattr(QtCore.Qt, "TextInteractionFlag", QtCore.Qt)
_ButtonBox = getattr(QtWidgets.QDialogButtonBox, "StandardButton", QtWidgets.QDialogButtonBox)
_Echo = getattr(QtWidgets.QLineEdit, "EchoMode", QtWidgets.QLineEdit)


class AboutDialog(QtWidgets.QDialog):
    """关于对话框：版本、构建标识、运行环境、数据库路径。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于 psUtil")
        self.setWindowFlag(_Win.WindowContextHelpButtonHint, False)
        self.setFixedWidth(440)

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 12)
        outer.setSpacing(12)

        head = QtWidgets.QHBoxLayout()
        head.setSpacing(14)
        self.icon_label = QtWidgets.QLabel()
        icon = parent._load_app_icon() if hasattr(parent, "_load_app_icon") else None
        if icon and not icon.isNull():
            self.icon_label.setPixmap(icon.pixmap(56, 56))
        head.addWidget(self.icon_label, 0, _Align.AlignTop)

        title_col = QtWidgets.QVBoxLayout()
        title_col.setSpacing(2)
        name = QtWidgets.QLabel("psUtil 密码管理")
        font = name.font()
        font.setPointSize(font.pointSize() + 4)
        font.setBold(True)
        name.setFont(font)
        title_col.addWidget(name)
        self.version_label = QtWidgets.QLabel(f"版本 {__version__}")
        self.version_label.setStyleSheet("color:#3c4043;")
        title_col.addWidget(self.version_label)
        head.addLayout(title_col, 1)
        outer.addLayout(head)

        line = QtWidgets.QFrame()
        line.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        line.setStyleSheet("color:#e0e0e0;")
        outer.addWidget(line)

        form = QtWidgets.QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(8)
        self.build_id_label = self._add_row(form, "构建标识:", get_build_id(), mono=True)
        runtime = (
            f"Python {sys.version_info.major}.{sys.version_info.minor}."
            f"{sys.version_info.micro} · PyQt{PYQT_VERSION} {QtCore.PYQT_VERSION_STR}"
        )
        self._add_row(form, "运行环境:", runtime)
        db_path = str(parent.ps.db_file_path) if hasattr(parent, "ps") else ""
        self.db_path_label = self._add_row(form, "数据库:", db_path, mono=True)
        outer.addLayout(form)

        buttons = QtWidgets.QDialogButtonBox(_ButtonBox.Ok)
        buttons.button(_ButtonBox.Ok).setText("关闭")
        buttons.accepted.connect(self.accept)
        outer.addWidget(buttons)

        self.adjustSize()

    @staticmethod
    def _add_row(form, label: str, value: str, mono: bool = False) -> QtWidgets.QLabel:
        widget = QtWidgets.QLabel(value)
        widget.setTextInteractionFlags(_TextFlag.TextSelectableByMouse)
        widget.setWordWrap(True)
        if mono:
            widget.setStyleSheet("font-family:Consolas,monospace; color:#202124;")
        form.addRow(label, widget)
        return widget


class PasswordManagerUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"psUtil 密码管理 {get_version_string()}")

        icon = self._load_app_icon()
        if icon:
            self.setWindowIcon(icon)
            QtWidgets.QApplication.setWindowIcon(icon)

        self.ps = psUtil()

        self._init_ui()
        self._load_servers(show_message=False)

        # 确保状态栏可见
        try:
            self.statusBar().show()
        except Exception:
            try:
                self.statusBar().setVisible(True)
            except Exception:
                pass

    def _load_app_icon(self):
        """优先从打包资源读取 app_icon.ico，找不到时回退为内置绘制图标。

        支持路径顺序：
        - PyInstaller onefile/onedir: _MEIPASS/icons/app_icon.ico
        - exe 目录及其 icons 子目录
        - exe 目录下的 _internal 及其 icons 子目录
        - 源码运行时的同级路径
        """
        def candidates():
            exe_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            meipass = Path(getattr(sys, "_MEIPASS", exe_dir))
            bases = [exe_dir, meipass, exe_dir / "_internal", meipass / "_internal"]
            for base in bases:
                yield base / "icons" / "app_icon.ico"
                yield base / "app_icon.ico"

        # 1) 尝试外部 ico
        for path in candidates():
            if path.exists():
                icon = QtGui.QIcon(str(path))
                if not icon.isNull():
                    return icon

        # 2) 回退内置绘制
        try:
            icon = QtGui.QIcon()
            for size, color in [(16, "#2d89ef"), (24, "#1e75d6"), (32, "#0f62bd")]:
                pix = QtGui.QPixmap(size, size)
                pix.fill(QtGui.QColor(color))
                painter = QtGui.QPainter(pix)
                painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
                pen = QtGui.QPen(QtGui.QColor("white"), max(2, size // 8))
                painter.setPen(pen)
                painter.drawLine(size * 0.25, size * 0.25, size * 0.75, size * 0.75)
                painter.drawLine(size * 0.75, size * 0.25, size * 0.25, size * 0.75)
                painter.end()
                icon.addPixmap(pix)
            return icon if not icon.isNull() else None
        except Exception:
            return None

    def _init_ui(self):
        tabs = QtWidgets.QTabWidget()

        # 生成 Tab
        gen_widget = QtWidgets.QWidget()
        gen_layout = QtWidgets.QGridLayout(gen_widget)

        gen_layout.addWidget(QtWidgets.QLabel("服务器名称:"), 0, 0)
        self.server_input = QtWidgets.QLineEdit()
        gen_layout.addWidget(self.server_input, 0, 1)

        gen_layout.addWidget(QtWidgets.QLabel("密码长度:"), 1, 0)
        self.length_spin = QtWidgets.QSpinBox()
        self.length_spin.setRange(8, 64)
        self.length_spin.setValue(12)
        gen_layout.addWidget(self.length_spin, 1, 1)

        self.generate_btn = QtWidgets.QPushButton("生成密码并保存")
        self.generate_btn.clicked.connect(self.generate_password)
        gen_layout.addWidget(self.generate_btn, 2, 1)

        gen_layout.addWidget(QtWidgets.QLabel("生成的密码:"), 3, 0)
        pw_layout = QtWidgets.QHBoxLayout()
        self.generated_pw = QtWidgets.QLineEdit()
        self.generated_pw.setReadOnly(True)
        pw_layout.addWidget(self.generated_pw)
        self.copy_gen_btn = QtWidgets.QPushButton("复制")
        self.copy_gen_btn.clicked.connect(lambda checked=False, w=self.generated_pw: self.copy_to_clipboard(w))
        pw_layout.addWidget(self.copy_gen_btn)
        gen_layout.addLayout(pw_layout, 3, 1)

        tabs.addTab(gen_widget, "生成")

        # 查询 Tab
        qry_widget = QtWidgets.QWidget()
        qry_layout = QtWidgets.QGridLayout(qry_widget)

        qry_layout.addWidget(QtWidgets.QLabel("选择服务器:"), 0, 0)
        self.server_combo = QtWidgets.QComboBox()
        self.server_combo.setEditable(False)
        qry_layout.addWidget(self.server_combo, 0, 1)

        self.refresh_btn = QtWidgets.QPushButton("刷新列表")
        self.refresh_btn.clicked.connect(lambda checked=False: self._load_servers(show_message=True))
        qry_layout.addWidget(self.refresh_btn, 0, 2)

        self.show_pw_btn = QtWidgets.QPushButton("显示最新密码")
        self.show_pw_btn.clicked.connect(self.show_latest_password)
        qry_layout.addWidget(self.show_pw_btn, 1, 1)

        self.delete_btn = QtWidgets.QPushButton("删除服务器记录")
        self.delete_btn.clicked.connect(self.delete_server)
        qry_layout.addWidget(self.delete_btn, 1, 2)

        qry_layout.addWidget(QtWidgets.QLabel("最新密码:"), 2, 0)
        self.q_latest_pw = QtWidgets.QLineEdit()
        self.q_latest_pw.setReadOnly(True)
        qry_layout.addWidget(self.q_latest_pw, 2, 1)

        self.copy_q_btn = QtWidgets.QPushButton("复制")
        self.copy_q_btn.clicked.connect(lambda checked=False, w=self.q_latest_pw: self.copy_to_clipboard(w))
        qry_layout.addWidget(self.copy_q_btn, 2, 2)

        tabs.addTab(qry_widget, "查询")

        # 添加 Tab：手工录入已有密码，不经过生成流程
        add_widget = QtWidgets.QWidget()
        add_layout = QtWidgets.QGridLayout(add_widget)

        add_layout.addWidget(QtWidgets.QLabel("服务器名称:"), 0, 0)
        self.add_server_input = QtWidgets.QLineEdit()
        add_layout.addWidget(self.add_server_input, 0, 1)

        add_layout.addWidget(QtWidgets.QLabel("密码:"), 1, 0)
        self.add_pw_input = QtWidgets.QLineEdit()
        self.add_pw_input.setEchoMode(_Echo.Password)
        add_layout.addWidget(self.add_pw_input, 1, 1)

        self.add_btn = QtWidgets.QPushButton("添加密码")
        self.add_btn.clicked.connect(self.add_password)
        add_layout.addWidget(self.add_btn, 2, 1)

        hint = QtWidgets.QLabel("服务器名与密码不能包含逗号或换行")
        hint.setStyleSheet("color:#5f6368;")
        add_layout.addWidget(hint, 3, 0, 1, 2)

        tabs.addTab(add_widget, "添加")

        self.setCentralWidget(tabs)
        self._init_menu()
        self._init_version_label()
        # 菜单栏会占掉一块高度，不加回去会把默认 150 的内容压扁
        self.resize(700, 150 + self.menuBar().sizeHint().height())

    def _init_menu(self):
        help_menu = self.menuBar().addMenu("帮助(&H)")
        self.about_action = help_menu.addAction("关于 psUtil(&A)")
        self.about_action.triggered.connect(self.show_about)

    def _init_version_label(self):
        """状态栏右侧常驻版本号；不会被 showMessage 的临时消息覆盖。"""
        self.version_label = QtWidgets.QLabel(get_version_string())
        self.version_label.setStyleSheet("color:#5f6368; padding:0 8px;")
        self.version_label.setToolTip(f"版本 {__version__}\n构建 {get_build_id()}")
        self.statusBar().addPermanentWidget(self.version_label)

    def show_about(self):
        AboutDialog(self).exec()

    def generate_password(self):
        server = self.server_input.text().strip()
        if not server:
            QtWidgets.QMessageBox.warning(self, "提示", "请输入服务器名称")
            return

        length = int(self.length_spin.value())
        try:
            pw = self.ps.generate_secure_password(length=length)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"生成密码失败: {e}")
            return

        self.generated_pw.setText(pw)

        try:
            self.ps.record_password(server, pw)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"写入数据库失败: {e}")
            return

        self._load_servers(select_server=server, show_message=False)
        self.copy_to_clipboard(self.generated_pw, show_msg=False)
        QtWidgets.QMessageBox.information(self, "完成", "密码已生成, 并保存到数据库")

    def _confirm_yes_no(self, title: str, message: str) -> bool:
        """Yes/No 确认框，兼容 PyQt5/6 的枚举位置。"""
        if PYQT_VERSION == 6:
            yes = QtWidgets.QMessageBox.StandardButton.Yes
            no = QtWidgets.QMessageBox.StandardButton.No
            accepted = QtWidgets.QMessageBox.StandardButton.Yes
        else:
            yes = QtWidgets.QMessageBox.Yes
            no = QtWidgets.QMessageBox.No
            accepted = QtWidgets.QMessageBox.Yes

        reply = QtWidgets.QMessageBox.question(self, title, message, yes | no)
        return reply == accepted

    @staticmethod
    def _has_forbidden_chars(text: str) -> bool:
        """记录用逗号分隔、按行存储，这两种字符会破坏记录格式。"""
        return any(ch in text for ch in (',', '\n', '\r'))

    def add_password(self):
        """手工添加一个服务器名与密码；服务器名已存在时先征求确认。"""
        server = self.add_server_input.text().strip()
        password = self.add_pw_input.text()

        if not server:
            QtWidgets.QMessageBox.warning(self, "提示", "请输入服务器名称")
            return
        if not password:
            QtWidgets.QMessageBox.warning(self, "提示", "请输入密码")
            return
        if self._has_forbidden_chars(server):
            QtWidgets.QMessageBox.warning(self, "提示", "服务器名称不能包含逗号或换行")
            return
        if self._has_forbidden_chars(password):
            QtWidgets.QMessageBox.warning(self, "提示", "密码不能包含逗号或换行")
            return

        try:
            exists = self.ps.server_exists(server)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"读取数据库失败: {e}")
            return

        if exists and not self._confirm_yes_no(
            "确认替换密码",
            f"服务器 '{server}' 已存在。是否用新密码替换当前密码？\n"
            "新密码会成为最新密码，旧记录仍会保留。",
        ):
            self.statusBar().showMessage("已取消，未添加", 2000)
            return

        try:
            self.ps.record_password(server, password)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"写入数据库失败: {e}")
            return

        self.add_pw_input.clear()
        self._load_servers(select_server=server, show_message=False)
        self.statusBar().showMessage(f"已为服务器 '{server}' 添加密码", 2000)

    def _load_servers(self, select_server: str = None, show_message: bool = False):
        try:
            servers = self.ps.get_servers()
        except Exception:
            servers = []

        self.server_combo.blockSignals(True)
        self.server_combo.clear()
        self.server_combo.addItems(servers)
        self.server_combo.blockSignals(False)

        if select_server and select_server in servers:
            idx = servers.index(select_server)
            self.server_combo.setCurrentIndex(idx)

        if show_message:
            try:
                self.statusBar().showMessage("刷新完成", 2000)
            except Exception:
                pass

    def show_latest_password(self):
        server = self.server_combo.currentText()
        if not server:
            QtWidgets.QMessageBox.warning(self, "提示", "请选择或刷新服务器列表")
            return

        try:
            pw = self.ps.get_password(server)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"读取数据库失败: {e}")
            return

        if not pw:
            QtWidgets.QMessageBox.information(self, "提示", "未找到该服务器的密码记录")
            self.q_latest_pw.setText("")
            return

        self.q_latest_pw.setText(pw)

    def copy_to_clipboard(self, widget, show_msg: bool = True):
        text = widget.text()
        if not text:
            return
        QtWidgets.QApplication.clipboard().setText(text)

        if show_msg:
            try:
                self.statusBar().showMessage("密码已复制到剪贴板", 1000)
            except Exception:
                pass

    def delete_server(self):
        server = self.server_combo.currentText()
        if not server:
            QtWidgets.QMessageBox.warning(self, "提示", "请选择或刷新服务器列表")
            return

        if not self._confirm_yes_no(
            "确认删除",
            f"确定要删除服务器 '{server}' 的所有记录吗？此操作不可恢复。",
        ):
            return

        try:
            deleted = self.ps.clear_server_records(server)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "错误", f"删除失败: {e}")
            return

        self._load_servers(show_message=True)
        self.q_latest_pw.setText("")
        self.statusBar().showMessage(f"已删除 {deleted} 条记录", 2000)


def main():
    app = QtWidgets.QApplication(sys.argv)
    win = PasswordManagerUI()
    win.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
