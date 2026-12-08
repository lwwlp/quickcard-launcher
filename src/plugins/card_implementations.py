import os
import subprocess
import webbrowser
from typing import Dict, Any, Optional
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFileDialog, QMessageBox,
                             QComboBox, QListWidget, QListWidgetItem, QAbstractItemView)
from src.core.plugin_interface import BaseCardAction


def _get_browse_start_directory(path_text: str) -> str:
    """Choose a useful, predictable starting directory for a path picker."""
    path = os.path.expandvars(os.path.expanduser((path_text or "").strip().strip('"')))
    if path:
        if os.path.isdir(path):
            return path
        parent = os.path.dirname(path)
        if parent and os.path.isdir(parent):
            return parent
    return os.path.expanduser("~")

class FolderCardAction(BaseCardAction):
    def get_type_name(self) -> str:
        return "folder"

    def execute(self, payload: Dict[str, Any], parent: Optional[QWidget] = None) -> bool:
        try:
            path = payload.get("path")
            if path and os.path.exists(path) and os.path.isdir(path):
                os.startfile(path)
                return True
            QMessageBox.warning(parent, "错误", f"无法打开文件夹：路径不存在或已失效。\n{path}")
        except Exception as e:
            QMessageBox.critical(parent, "错误", f"系统调用异常：\n{str(e)}")
        return False

    def get_config_widget(self, current_payload: Optional[Dict[str, Any]] = None) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        path_edit = QLineEdit()
        path_edit.setPlaceholderText("文件夹路径...")
        if current_payload:
            path_edit.setText(current_payload.get("path", ""))

        browse_btn = QPushButton("浏览")
        # 直接在 lambda 中捕获局部变量 path_edit
        browse_btn.clicked.connect(lambda: self._browse(path_edit))

        layout.addWidget(path_edit)
        layout.addWidget(browse_btn)
        
        widget.path_edit = path_edit
        return widget

    def _browse(self, edit_widget: QLineEdit):
        # 使用 QLineEdit 所在窗口作为父窗口，确保文件对话框跟随主程序置顶
        start_dir = _get_browse_start_directory(edit_widget.text())
        dir_path = QFileDialog.getExistingDirectory(edit_widget.window(), "选择文件夹", start_dir)
        if dir_path:
            edit_widget.setText(dir_path)

    def get_payload_from_widget(self, widget: QWidget) -> Dict[str, Any]:
        return {"path": widget.path_edit.text()}

class FileCardAction(BaseCardAction):
    def get_type_name(self) -> str:
        return "file"

    def execute(self, payload: Dict[str, Any], parent: Optional[QWidget] = None) -> bool:
        try:
            path = payload.get("path")
            if path and os.path.exists(path) and os.path.isfile(path):
                os.startfile(path)
                return True
            QMessageBox.warning(parent, "错误", f"无法打开文件：文件不存在或已失效。\n{path}")
        except Exception as e:
            QMessageBox.critical(parent, "错误", f"系统调用异常：\n{str(e)}")
        return False

    def get_config_widget(self, current_payload: Optional[Dict[str, Any]] = None) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        path_edit = QLineEdit()
        path_edit.setPlaceholderText("文件路径...")
        if current_payload:
            path_edit.setText(current_payload.get("path", ""))

        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(lambda: self._browse(path_edit))

        layout.addWidget(path_edit)
        layout.addWidget(browse_btn)
        
        widget.path_edit = path_edit
        return widget

    def _browse(self, edit_widget: QLineEdit):
        start_dir = _get_browse_start_directory(edit_widget.text())
        file_path, _ = QFileDialog.getOpenFileName(edit_widget.window(), "选择文件", start_dir)
        if file_path:
            edit_widget.setText(file_path)

    def get_payload_from_widget(self, widget: QWidget) -> Dict[str, Any]:
        return {"path": widget.path_edit.text()}

class URLCardAction(BaseCardAction):
    def get_type_name(self) -> str:
        return "url"

    def execute(self, payload: Dict[str, Any], parent: Optional[QWidget] = None) -> bool:
        try:
            url = payload.get("url")
            if url:
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                webbrowser.open(url)
                return True
            QMessageBox.warning(parent, "错误", f"无效的网址：\n{url}")
        except Exception as e:
            QMessageBox.critical(parent, "错误", f"浏览器调用异常：\n{str(e)}")
        return False

    def get_config_widget(self, current_payload: Optional[Dict[str, Any]] = None) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        url_edit = QLineEdit()
        url_edit.setPlaceholderText("例如: https://www.google.com")
        if current_payload:
            url_edit.setText(current_payload.get("url", ""))

        layout.addWidget(url_edit)
        
        widget.url_edit = url_edit
        return widget

    def get_payload_from_widget(self, widget: QWidget) -> Dict[str, Any]:
        return {"url": widget.url_edit.text()}


class CombinationCardAction(BaseCardAction):
    """Execute an ordered sequence of file, folder, and URL actions."""

    TYPE_LABELS = {"folder": "文件夹", "file": "文件", "url": "网页"}

    def get_type_name(self) -> str:
        return "combination"

    def execute(self, payload: Dict[str, Any], parent: Optional[QWidget] = None) -> bool:
        actions = payload.get("actions", [])
        if not isinstance(actions, list) or not actions:
            QMessageBox.warning(parent, "组合卡片", "请先为组合卡片添加至少一个动作。")
            return False

        for index, action in enumerate(actions, start=1):
            action_type = action.get("type") if isinstance(action, dict) else None
            plugin = {"folder": FolderCardAction(), "file": FileCardAction(), "url": URLCardAction()}.get(action_type)
            if not plugin:
                QMessageBox.warning(parent, "组合卡片", f"第 {index} 步的动作类型无效，已停止执行。")
                return False
            if not plugin.execute(action.get("payload", {}), parent):
                QMessageBox.warning(parent, "组合卡片", f"执行到第 {index} 步（{self.TYPE_LABELS[action_type]}）失败，后续动作未执行。")
                return False
        return True

    def get_config_widget(self, current_payload: Optional[Dict[str, Any]] = None) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        self._working_actions = [
            {"type": item.get("type", "file"), "payload": dict(item.get("payload", {}))}
            for item in (current_payload or {}).get("actions", []) if isinstance(item, dict)
        ]
        action_list = QListWidget()
        action_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        action_list.setMinimumHeight(90)
        self._refresh_action_list(action_list)

        type_combo = QComboBox()
        for key, label in self.TYPE_LABELS.items():
            type_combo.addItem(label, key)
        value_edit = QLineEdit()
        browse_btn = QPushButton("浏览")
        add_btn = QPushButton("添加")
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(type_combo)
        row.addWidget(value_edit, 1)
        row.addWidget(browse_btn)
        row.addWidget(add_btn)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        move_up_btn, move_down_btn, remove_btn = QPushButton("上移"), QPushButton("下移"), QPushButton("删除")
        controls.addWidget(move_up_btn)
        controls.addWidget(move_down_btn)
        controls.addWidget(remove_btn)
        controls.addStretch(1)

        type_combo.currentIndexChanged.connect(lambda: self._update_input_for_type(type_combo, value_edit, browse_btn))
        browse_btn.clicked.connect(lambda: self._browse_action(type_combo.currentData(), value_edit))
        add_btn.clicked.connect(lambda: self._add_action(type_combo.currentData(), value_edit, action_list))
        remove_btn.clicked.connect(lambda: self._remove_action(action_list))
        move_up_btn.clicked.connect(lambda: self._move_action(action_list, -1))
        move_down_btn.clicked.connect(lambda: self._move_action(action_list, 1))

        layout.addWidget(QLabel("按顺序执行（至少添加一项）："))
        layout.addWidget(action_list)
        layout.addLayout(row)
        layout.addLayout(controls)
        widget.action_list = action_list
        widget.actions = self._working_actions
        self._update_input_for_type(type_combo, value_edit, browse_btn)
        return widget

    def _refresh_action_list(self, action_list: QListWidget):
        action_list.clear()
        for index, action in enumerate(self._working_actions, start=1):
            kind = action["type"]
            value = action["payload"].get("url" if kind == "url" else "path", "")
            action_list.addItem(QListWidgetItem(f"{index}. {self.TYPE_LABELS.get(kind, kind)}：{value}"))

    def _update_input_for_type(self, type_combo, value_edit, browse_btn):
        kind = type_combo.currentData()
        value_edit.clear()
        value_edit.setPlaceholderText("输入网页地址" if kind == "url" else ("选择文件夹路径" if kind == "folder" else "选择文件路径"))
        browse_btn.setVisible(kind != "url")

    def _browse_action(self, kind, value_edit):
        start_dir = _get_browse_start_directory(value_edit.text())
        if kind == "folder":
            value = QFileDialog.getExistingDirectory(value_edit.window(), "选择文件夹", start_dir)
        else:
            value, _ = QFileDialog.getOpenFileName(value_edit.window(), "选择文件", start_dir)
        if value:
            value_edit.setText(value)

    def _add_action(self, kind, value_edit, action_list):
        value = value_edit.text().strip()
        if not value:
            QMessageBox.information(value_edit.window(), "组合卡片", "请先输入或选择路径/网址。")
            return
        key = "url" if kind == "url" else "path"
        self._working_actions.append({"type": kind, "payload": {key: value}})
        self._refresh_action_list(action_list)
        action_list.setCurrentRow(len(self._working_actions) - 1)
        value_edit.clear()

    def _remove_action(self, action_list):
        row = action_list.currentRow()
        if 0 <= row < len(self._working_actions):
            self._working_actions.pop(row)
            self._refresh_action_list(action_list)
            if self._working_actions:
                action_list.setCurrentRow(min(row, len(self._working_actions) - 1))

    def _move_action(self, action_list, delta):
        row = action_list.currentRow()
        target = row + delta
        if 0 <= row < len(self._working_actions) and 0 <= target < len(self._working_actions):
            self._working_actions[row], self._working_actions[target] = self._working_actions[target], self._working_actions[row]
            self._refresh_action_list(action_list)
            action_list.setCurrentRow(target)

    def get_payload_from_widget(self, widget: QWidget) -> Dict[str, Any]:
        return {"actions": [dict(type=item["type"], payload=dict(item["payload"])) for item in widget.actions]}
