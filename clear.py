import sys
import os
import winreg
import ctypes
import subprocess
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QListWidget, QListWidgetItem,
                             QLabel, QMessageBox, QCheckBox)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon

class ClearTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("快捷卡片 - 残留清理工具")
        self.resize(600, 450)
        self._init_ui()
        self.refresh_list()

    def _init_ui(self):
        # 延续主程序的黑金风格
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0a0a0a;
            }
            QLabel {
                color: #d4af37;
                font-family: 'Microsoft YaHei';
                font-size: 14px;
            }
            QListWidget {
                background-color: #1a1a1a;
                border: 1px solid #333;
                border-radius: 8px;
                color: #ecf0f1;
                padding: 10px;
                outline: none;
            }
            QListWidget::item {
                padding: 10px;
                border-bottom: 1px solid #2a2a2a;
            }
            QListWidget::item:selected {
                background-color: #333;
                color: #d4af37;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c2c2c, stop:1 #1a1a1a);
                color: #d4af37;
                border: 1px solid #d4af37;
                border-radius: 4px;
                padding: 8px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #d4af37;
                color: #000;
            }
            QPushButton#danger {
                border-color: #c0392b;
                color: #c0392b;
            }
            QPushButton#danger:hover {
                background: #c0392b;
                color: #fff;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("Windows 设置 - 托盘图标记录清理")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 5px;")
        layout.addWidget(title)

        desc = QLabel("说明：勾选下方需要清除的历史记录。这些记录通常属于已移动或旧版本的程序。")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(desc)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        # 底部按钮
        btn_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("刷新列表")
        self.refresh_btn.clicked.connect(self.refresh_list)
        
        self.delete_btn = QPushButton("删除选中项")
        self.delete_btn.setObjectName("danger")
        self.delete_btn.clicked.connect(self.delete_selected)
        
        self.restart_explorer_btn = QPushButton("重启资源管理器")
        self.restart_explorer_btn.clicked.connect(self.restart_explorer)
        
        btn_layout.addWidget(self.refresh_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addWidget(self.restart_explorer_btn)
        layout.addLayout(btn_layout)

    def refresh_list(self):
        self.list_widget.clear()
        
        # 路径 1: Windows 11 风格 (支持单独删除)
        path_win11 = r"Control Panel\NotifyIconSettings"
        # 路径 2: Windows 10/7 风格 (通常只能全量重置)
        path_win10 = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\TrayNotify"
        
        keywords = ["快捷卡片", "python"]
        found_any = False
        
        # 尝试 Windows 11 的精准扫描
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path_win11, 0, winreg.KEY_READ) as key:
                i = 0
                while True:
                    try:
                        name = winreg.EnumKey(key, i)
                        sub_path = f"{path_win11}\\{name}"
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_path, 0, winreg.KEY_READ) as sub_key:
                            try:
                                exe_path, _ = winreg.QueryValueEx(sub_key, "ExecutablePath")
                                if any(k.lower() in exe_path.lower() for k in keywords):
                                    item = QListWidgetItem(exe_path)
                                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                                    item.setCheckState(Qt.CheckState.Unchecked)
                                    item.setData(Qt.ItemDataRole.UserRole, name) 
                                    self.list_widget.addItem(item)
                                    found_any = True
                            except OSError:
                                pass
                    except OSError:
                        break
                    i += 1
        except OSError:
            # 如果路径 1 不存在，则说明可能是 Windows 10 或更早版本
            print("NotifyIconSettings 路径不存在，尝试检测旧版缓存...")

        if not found_any:
            msg = "您的系统版本可能不支持精准扫描记录。\n建议点击下方【重置所有图标缓存】来清理所有残留。"
            self.list_widget.addItem(msg)
            # 动态添加一个全量重置按钮
            if not hasattr(self, 'full_reset_btn'):
                self.full_reset_btn = QPushButton("重置所有图标缓存 (推荐)")
                self.full_reset_btn.setObjectName("danger")
                self.full_reset_btn.clicked.connect(self.full_reset_action)
                self.centralWidget().layout().insertWidget(3, self.full_reset_btn)

    def full_reset_action(self):
        reply = QMessageBox.warning(self, "确认全量重置", 
                                     "此操作将清除所有程序的托盘展示记录（不仅是本项目）。\n"
                                     "这通常是解决 Windows 10 托盘残留的唯一方法。\n"
                                     "执行后会自动重启资源管理器。是否继续？",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            path = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\TrayNotify"
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS) as key:
                    values = ["IconStreams", "PastIconsStream"]
                    for v in values:
                        try:
                            winreg.DeleteValue(key, v)
                        except OSError:
                            pass
                QMessageBox.information(self, "成功", "已重置缓存，正在为您重启资源管理器...")
                self.restart_explorer(silent=True)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"重置失败: {e}")

    def delete_selected(self):
        ids_to_delete = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                reg_id = item.data(Qt.ItemDataRole.UserRole)
                if reg_id:
                    ids_to_delete.append(reg_id)
        
        if not ids_to_delete:
            QMessageBox.information(self, "提示", "请先勾选要删除的项目。")
            return

        reply = QMessageBox.question(self, "确认删除", f"确定要删除这 {len(ids_to_delete)} 条记录吗？",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            path = r"Control Panel\NotifyIconSettings"
            success_count = 0
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS) as key:
                    for reg_id in ids_to_delete:
                        try:
                            winreg.DeleteKey(key, reg_id)
                            success_count += 1
                        except OSError:
                            pass
                
                QMessageBox.information(self, "成功", f"成功删除 {success_count} 条记录。")
                self.refresh_list()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除过程中发生异常: {e}")

    def restart_explorer(self, silent=False):
        if not silent:
            reply = QMessageBox.question(self, "重启资源管理器", "确定要重启资源管理器吗？",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
                
        try:
            subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], capture_output=True)
            os.startfile("explorer.exe")
            if not silent:
                QMessageBox.information(self, "已完成", "资源管理器已重启。")
        except Exception as e:
            if not silent:
                QMessageBox.critical(self, "错误", f"重启失败: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 设置应用图标
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
        
    tool = ClearTool()
    tool.show()
    sys.exit(app.exec())
