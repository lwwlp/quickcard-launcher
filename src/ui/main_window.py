import os
import sys
import json
import hashlib
import tempfile
import shutil
import subprocess
import uuid
from pathlib import PurePosixPath
from PyQt6.QtWidgets import (QMainWindow, QScrollArea, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QDialog, 
                             QLineEdit, QComboBox, QColorDialog,
                             QMessageBox, QFrame, QSystemTrayIcon, QMenu,
                             QCheckBox, QStyle, QStyleOptionButton, QStyleOptionComboBox,
                             QHBoxLayout, QSizePolicy, QGridLayout, QDialogButtonBox)
import traceback
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QParallelAnimationGroup, QEasingCurve, QRectF, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QPixmap, QPainter, QPen
from src.ui.widgets import FlowLayout, CardWidget, FloatingWidget
from src.ui.themes import ThemeManager
from src.core.config_manager import APP_VERSION, ConfigManager
from src.plugins import PLUGINS, PLUGIN_LABELS
from src.ui.mouse_locator import RippleWidget, MouseListenerManager

UPDATE_PRODUCT_ID = "quickcard-launcher"
UPDATE_PLATFORM = "windows-x64"
UPDATE_MANIFEST = r"\\nas\固态移动硬盘\Codex软件升级仓库\quickcard-launcher\latest-windows-x64.json"


class UpdateWorker(QThread):
    progress = pyqtSignal(int)
    finished_update = pyqtSignal(dict)

    def __init__(self, download=False, package_info=None, parent=None):
        super().__init__(parent)
        self.download = download
        self.package_info = package_info

    def run(self):
        try:
            if not self.download:
                with open(UPDATE_MANIFEST, "r", encoding="utf-8") as manifest_file:
                    manifest = json.load(manifest_file)
                if manifest.get("schema_version") != 1 or manifest.get("product_id") != UPDATE_PRODUCT_ID or manifest.get("platform") != UPDATE_PLATFORM:
                    raise ValueError("更新清单中的产品、平台或协议版本不匹配。")
                version = manifest.get("version", "")
                if not isinstance(version, str) or not version.replace(".", "").isdigit() or version.endswith(".") or len(version.split(".")) > 3:
                    raise ValueError("更新清单中的版本号无效。")
                size_bytes = manifest.get("size_bytes")
                sha256 = manifest.get("sha256", "")
                if not isinstance(size_bytes, int) or isinstance(size_bytes, bool) or size_bytes <= 0 or not isinstance(sha256, str) or len(sha256) != 64 or any(char not in "0123456789abcdefABCDEF" for char in sha256):
                    raise ValueError("更新包大小或 SHA-256 字段无效。")
                relative_package = PurePosixPath(manifest.get("package", ""))
                if relative_package.is_absolute() or ".." in relative_package.parts:
                    raise ValueError("更新包路径无效。")
                package_path = os.path.normpath(os.path.join(os.path.dirname(UPDATE_MANIFEST), *relative_package.parts))
                if os.path.commonpath((os.path.dirname(UPDATE_MANIFEST), package_path)) != os.path.dirname(UPDATE_MANIFEST):
                    raise ValueError("更新包路径超出产品目录。")
                if not manifest.get("entry_point") or os.path.basename(manifest["entry_point"]) != manifest["entry_point"]:
                    raise ValueError("更新清单入口文件名称无效。")
                self.finished_update.emit({"kind": "manifest", "manifest": manifest, "package_path": package_path})
                return

            info = self.package_info
            staging_dir = tempfile.mkdtemp(prefix="quickcard-update-")
            target = os.path.join(staging_dir, os.path.basename(info["package_path"]))
            digest = hashlib.sha256()
            size = 0
            with open(info["package_path"], "rb") as source, open(target, "wb") as output:
                expected_size = max(1, info["manifest"]["size_bytes"])
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
                    self.progress.emit(min(99, int(size * 100 / expected_size)))
            if size != info["manifest"]["size_bytes"] or digest.hexdigest().lower() != info["manifest"]["sha256"].lower():
                os.remove(target)
                os.rmdir(staging_dir)
                raise ValueError("更新包大小或 SHA-256 校验失败，已删除下载文件。")
            self.progress.emit(100)
            self.finished_update.emit({"kind": "download", "path": target, "version": info["manifest"]["version"]})
        except Exception as error:
            self.finished_update.emit({"kind": "error", "message": str(error)})


class AddEditDialog(QDialog):
    """添加或编辑卡片的对话框。"""
    def __init__(self, parent=None, card_data=None):
        super().__init__(parent)
        self.theme_name = parent.theme_combo.currentText() if parent and hasattr(parent, "theme_combo") else "标准经典"
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint) # 确保对话框在置顶窗口之上
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("创建卡片" if not card_data or not card_data.get("id") else "编辑卡片")
        self.setMinimumSize(410, 300)
        self.resize(520, 430)
        self.card_data = card_data or {}
        self._init_ui()

    def _init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 8, 10, 8)
        root_layout.setSpacing(2)
        self.form_layout = QGridLayout()
        self.form_layout.setContentsMargins(0, 0, 0, 0)
        self.form_layout.setHorizontalSpacing(6)
        self.form_layout.setVerticalSpacing(2)
        self.form_layout.setColumnMinimumWidth(0, 54)
        self.form_layout.setColumnStretch(1, 1)
        
        # 标题
        self.title_edit = QLineEdit()
        self.title_edit.setFixedHeight(28)
        self.title_edit.setText(self.card_data.get("title", ""))
        self.form_layout.addWidget(QLabel("标题:"), 0, 0)
        self.form_layout.addWidget(self.title_edit, 0, 1)

        # 类型
        self.type_combo = QComboBox()
        self.type_combo.setFixedHeight(30)
        for type_key in PLUGINS:
            self.type_combo.addItem(PLUGIN_LABELS.get(type_key, type_key), type_key)
        if self.card_data.get("type"):
            saved_type_index = self.type_combo.findData(self.card_data.get("type"))
            if saved_type_index >= 0:
                self.type_combo.setCurrentIndex(saved_type_index)
        self.type_combo.currentIndexChanged.connect(
            lambda index: QTimer.singleShot(0, lambda: self._on_type_changed(self.type_combo.itemData(index)))
        )
        self.form_layout.addWidget(QLabel("类型:"), 1, 0)
        self.form_layout.addWidget(self.type_combo, 1, 1)

        # 颜色
        self.color_btn = QPushButton("选择颜色")
        self.color_btn.setFixedHeight(30)
        self.current_color = self.card_data.get("style", {}).get("color", "#2c3e50")
        self._update_color_swatch()
        self.color_btn.clicked.connect(self._pick_color)
        self.form_layout.addWidget(QLabel("背景颜色:"), 2, 0)
        self.form_layout.addWidget(self.color_btn, 2, 1)

        # 插件特有配置区
        self.plugin_widget_container = QWidget()
        self.plugin_layout = QVBoxLayout(self.plugin_widget_container)
        self.plugin_layout.setContentsMargins(0, 0, 0, 0)
        self.plugin_widget_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.plugin_widget_container.setMinimumHeight(34)
        self.form_layout.addWidget(QLabel("配置:"), 3, 0)
        self.form_layout.addWidget(self.plugin_widget_container, 3, 1)
        self.form_layout.setRowStretch(3, 1)
        
        # 确定/取消
        button_box = QWidget(self)
        button_layout = QHBoxLayout(button_box)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(6)
        self.ok_btn = QPushButton("确定")
        self.cancel_btn = QPushButton("取消")
        for button in (self.ok_btn, self.cancel_btn):
            button.setFixedHeight(30)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        self.ok_btn.setText("确定")
        self.cancel_btn.setText("取消")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)

        root_layout.addLayout(self.form_layout)
        root_layout.addStretch(1)
        root_layout.addWidget(button_box)

        # 初始化插件配置 UI
        self._on_type_changed(self.type_combo.currentData())
        self._apply_dialog_style()
        self.ensurePolished()

    def _apply_dialog_style(self):
        self.setObjectName("card_editor_dialog")
        self.setStyleSheet(ThemeManager.get_card_editor_style_sheet())

    def _pick_color(self):
        # 显式传递对话框为父窗口，并设置初始颜色，确保系统调色板置顶
        initial_color = QColor(self.current_color)
        color = QColorDialog.getColor(initial_color, self, "选择卡片颜色")
        if color.isValid():
            self.current_color = color.name()
            self._update_color_swatch()

    def _update_color_swatch(self):
        swatch = QPixmap(16, 16)
        swatch.fill(QColor(self.current_color))
        self.color_btn.setIcon(QIcon(swatch))
        self.color_btn.setText(f"选择颜色  {self.current_color.upper()}")

    def _on_type_changed(self, type_name):
        print(f"Switching type to: {type_name}")
        # 清除旧的配置 UI
        while self.plugin_layout.count() > 0:
            item = self.plugin_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
                item.widget().deleteLater()
        
        # 加载新插件配置 UI
        plugin = PLUGINS.get(type_name)
        if plugin:
            payload = self.card_data.get("payload") if self.card_data.get("type") == type_name else None
            self.current_plugin_widget = plugin.get_config_widget(payload)
            self.plugin_layout.addWidget(self.current_plugin_widget)
            if type_name == "combination":
                self.current_plugin_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                self.current_plugin_widget.setMinimumHeight(220)
                self.plugin_widget_container.setMinimumHeight(220)
                self.resize(max(self.width(), 520), max(self.height(), 470))
            else:
                self.current_plugin_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                self.current_plugin_widget.setMinimumHeight(30)
                self.plugin_widget_container.setMinimumHeight(34)
        
        self.ok_btn.setEnabled(True)

    def get_data(self) -> dict:
        try:
            type_name = self.type_combo.currentData()
            plugin = PLUGINS.get(type_name)
            
            # 防御性检查：确保插件组件已加载
            if not self.current_plugin_widget:
                return self.card_data

            payload = plugin.get_payload_from_widget(self.current_plugin_widget) if plugin else {}
            
            return {
                "id": self.card_data.get("id", str(uuid.uuid4())),
                "type": type_name,
                "title": self.title_edit.text(),
                "style": {"color": self.current_color},
                "payload": payload
            }
        except Exception as e:
            print(f"Error in get_data: {e}")
            traceback.print_exc()
            return self.card_data


class ToolbarThemeCombo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        arrow = self.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxArrow, self
        ).center()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#eaf1ff"), 1.5))
        x, y = arrow.x(), arrow.y()
        painter.drawLine(x - 3, y - 1, x, y + 2)
        painter.drawLine(x, y + 2, x + 3, y - 1)


class ToolbarSwitch(QCheckBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        indicator = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self)
        track = QRectF(indicator)
        checked = self.isChecked()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#557fae" if checked else "#48586d"))
        painter.drawRoundedRect(track, 8, 8)
        painter.setBrush(QColor("#f2f6ff"))
        knob_x = track.right() - 14 if checked else track.left() + 2
        painter.drawEllipse(QRectF(knob_x, track.top() + 2, 12, 12))


class AdaptiveToolbar(QWidget):
    """使用单行紧凑排列工具栏控件。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._controls = []
        self._spacing = 6
        self._outer_margins = (10, 4, 8, 4)
        self._layout_root = QVBoxLayout(self)
        self._layout_root.setContentsMargins(*self._outer_margins)
        self._layout_root.setSpacing(3)
        self._row = None

    def set_controls(self, controls, spacing=6, margins=(10, 4, 8, 4)):
        self._controls = controls
        self._spacing = spacing
        self._outer_margins = margins
        self._layout_root.setContentsMargins(*margins)
        while self._layout_root.count():
            item = self._layout_root.takeAt(0)
            if item.layout():
                self._row = item.layout()
                break
        if self._row is None:
            self._row = QHBoxLayout()
            self._layout_root.addLayout(self._row)
        self._row.setSpacing(spacing)
        self._row.addStretch(1)
        for control in controls:
            self._row.addWidget(control)
        self.setMinimumHeight(self._layout_root.sizeHint().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)


class MainWindow(QMainWindow):
    """主窗口。"""
    def __init__(self):
        super().__init__()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("快捷卡片启动器")
        self.setAcceptDrops(True)
        self.setMinimumSize(680, 480)
        self.resize(self.minimumSize())
        self.config_manager = ConfigManager()
        
        # 初始化鼠标定位动画窗口及后台键盘监听器
        self.ripple_widget = RippleWidget()
        self.mouse_listener = MouseListenerManager(self._trigger_ripple)
        
        # 初始化悬浮球
        self.floating_ball = FloatingWidget(self) # 显式设置父对象
        self.floating_ball.doubleClicked.connect(self._on_expand)
        self.floating_ball.showRequested.connect(self._on_expand)
        self._shrink_animation = None
        available_geo = self.screen().availableGeometry()
        
        # 将悬浮球初始定位在屏幕右上角
        self.floating_ball.move(available_geo.right() - self.floating_ball.width() + 1 - 16, available_geo.top() + 16)
        
        initial_theme = self.config_manager.get_theme()
        if initial_theme not in ThemeManager.THEMES:
            initial_theme = "标准经典"
        
        self._init_ui(initial_theme)
        self.setStyleSheet(ThemeManager.get_style_sheet(initial_theme))
        self._init_tray()
        
        # 初始化鼠标定位功能的开启状态
        self.find_mouse_enabled = self.config_manager.get_find_mouse_enabled()
        self.mouse_btn.setChecked(self.find_mouse_enabled)
        if self.find_mouse_enabled:
            self.mouse_listener.start()
        
        self._apply_theme(initial_theme)
        
        self.reload_cards()
        self.winId()  # 首次显示前创建原生窗口，以便计入标题栏和边框。
        self._center_on_screen()

    def _init_tray(self):
        """初始化系统托盘。"""
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "icon.png")
        icon = QIcon(icon_path)
        self.tray_icon.setIcon(icon)
        self.setWindowIcon(icon)
        
        # 托盘菜单
        tray_menu = QMenu()
        show_action = tray_menu.addAction("显示程序")
        show_action.triggered.connect(self._on_expand)
        quit_action = tray_menu.addAction("退出程序")
        quit_action.triggered.connect(self._on_real_quit)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible() and reason == QSystemTrayIcon.ActivationReason.Trigger:
                self.hide()
            else:
                self._on_expand()

    def _init_ui(self, initial_theme):
        # 中央部件
        central_widget = QWidget()
        central_widget.setObjectName("central_widget")
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 8, 10, 10)
        main_layout.setSpacing(6)

        # 顶部工具栏
        toolbar_panel = AdaptiveToolbar()
        self.toolbar_panel = toolbar_panel
        toolbar_panel.setObjectName("launcher_toolbar")
        toolbar_panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        toolbar_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        toolbar_panel.setStyleSheet("""
            QWidget#launcher_toolbar {
                background: rgba(13, 26, 47, 222);
                border-radius: 8px;
            }
            QWidget#launcher_toolbar QLabel {
                color: #eaf1ff;
                font-weight: 600;
            }
            QWidget#launcher_toolbar QPushButton,
            QWidget#launcher_toolbar QComboBox,
            QWidget#launcher_toolbar QCheckBox {
                background: transparent;
                color: #eaf1ff;
                border: 1px solid transparent;
                border-radius: 6px;
                padding: 0 7px;
                font-weight: 500;
            }
            QWidget#launcher_toolbar QPushButton:hover,
            QWidget#launcher_toolbar QComboBox:hover,
            QWidget#launcher_toolbar QCheckBox:hover { background: #263a54; }
            QWidget#launcher_toolbar QPushButton:pressed { background: #354d69; }
            QWidget#launcher_toolbar QPushButton:focus,
            QWidget#launcher_toolbar QComboBox:focus,
            QWidget#launcher_toolbar QCheckBox:focus { border-color: #9ec3f1; }
            QWidget#launcher_toolbar QComboBox { padding-right: 22px; }
            QWidget#launcher_toolbar QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 20px;
                border: none;
            }
            QWidget#launcher_toolbar QComboBox::down-arrow { image: none; }
            QWidget#launcher_toolbar QComboBox QAbstractItemView {
                background: #182a43;
                color: #eaf1ff;
                selection-background-color: #365779;
                selection-color: #ffffff;
            }
            QWidget#launcher_toolbar QCheckBox { spacing: 6px; }
            QWidget#launcher_toolbar QCheckBox::indicator {
                width: 28px;
                height: 16px;
                background: transparent;
            }
            QWidget#launcher_toolbar QPushButton#add_card {
                background: #3b5e85;
                font-weight: 600;
            }
            QWidget#launcher_toolbar QPushButton#add_card:hover { background: #486f9b; }
            QWidget#launcher_toolbar QPushButton#add_card:pressed { background: #324f72; }
            QWidget#launcher_toolbar[starlight="true"] {
                background: rgba(4, 21, 53, 232);
                border: 1px solid #246eac;
            }
            QWidget#launcher_toolbar[starlight="true"] QPushButton#add_card {
                background: #1267b7;
            }
            QWidget#launcher_toolbar[starlight="true"] QPushButton#add_card:hover { background: #197ad1; }
            QWidget#launcher_toolbar[starlight="true"] QPushButton#add_card:pressed { background: #10528f; }
        """)
        self.theme_combo = ToolbarThemeCombo()
        self.theme_combo.addItems(list(ThemeManager.THEMES.keys()))
        self.theme_combo.setCurrentText(initial_theme)
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        
        self.add_btn = QPushButton("+ 添加卡片")
        self.add_btn.setObjectName("add_card")
        self.add_btn.clicked.connect(self._on_add_card)

        self.update_btn = QPushButton("在线升级")
        self.update_btn.clicked.connect(self._check_for_updates)
        self.quit_btn = QPushButton("完全退出")
        self.quit_btn.clicked.connect(self._on_real_quit)
        
        # 找鼠标开关按钮
        self.mouse_btn = ToolbarSwitch("找鼠标")
        self.mouse_btn.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.mouse_btn.clicked.connect(self._toggle_mouse_locator)

        for control in (self.theme_combo, self.mouse_btn, self.update_btn,
                        self.quit_btn, self.add_btn):
            control.setFixedHeight(28)

        self.version_label = QLabel(
            f'<span style="color:#f45b69">我</span>'
            f'<span style="color:#f7b32b">的</span>'
            f'<span style="color:#70c1b3">卡</span>'
            f'<span style="color:#5fa8d3">片</span> '
            f'{APP_VERSION.rsplit(".", 1)[0]}版'
        )
        self.version_label.setTextFormat(Qt.TextFormat.RichText)
        self.version_label.setMinimumWidth(self.version_label.sizeHint().width())
        toolbar_panel.set_controls([
            self.version_label, self.theme_combo, self.mouse_btn, self.update_btn,
            self.quit_btn, self.add_btn,
        ])
        main_layout.addWidget(toolbar_panel)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        self.container = QWidget()
        self.container.setObjectName("container")
        self.container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.flow_layout = FlowLayout(self.container, margin=6, spacing=6)
        self.flow_layout.setContentsMargins(8, 8, 8, 8)
        scroll.setWidget(self.container)
        
        main_layout.addWidget(scroll)

    def reload_cards(self):
        print("Reloading cards...")
        # 彻底清除现有布局项并释放内存
        while self.flow_layout.count() > 0:
            item = self.flow_layout.takeAt(0)
            if item:
                w = item.widget()
                if w:
                    w.hide()
                    w.deleteLater()
        
        # 重新加载
        cards = self.config_manager.get_cards()
        current_theme = self.theme_combo.currentText()
        for card_data in cards:
            card_widget = CardWidget(card_data)
            card_widget.clicked.connect(self._on_card_clicked)
            card_widget.edit_requested.connect(self._on_edit_card)
            card_widget.delete_requested.connect(self._on_delete_card)
            card_widget.move_requested.connect(self._on_move_card)
            card_widget.set_theme(current_theme) # 确保初始主题正确
            self.flow_layout.addWidget(card_widget)
            card_widget.show() # 显式触发显示以便布局能够立即捕获
            
        # 强制强制布局生效
        self.flow_layout.activate()
        self.container.adjustSize()

    def _on_move_card(self, card_id, direction):
        """处理卡片排序移动。"""
        self.config_manager.move_card(card_id, direction)
        QTimer.singleShot(0, self.reload_cards)

    def _on_card_clicked(self, card_id):
        try:
            # 查找卡片数据并执行
            cards = self.config_manager.get_cards()
            for card in cards:
                if card["id"] == card_id:
                    plugin = PLUGINS.get(card["type"])
                    if plugin:
                        if plugin.execute(card["payload"], self):
                            self._on_shrink()
                        else:
                            print(f"Failed to execute action for {card['title']}")
                    break
        except Exception as e:
            print(f"Error executing card {card_id}: {e}")
            traceback.print_exc()
            self._show_message(QMessageBox.Icon.Critical, "运行错误", f"执行动作时发生异常：\n{str(e)}")

    def _on_add_card(self):
        dialog = AddEditDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_card = dialog.get_data()
            self.config_manager.add_card(new_card)
            QTimer.singleShot(0, self.reload_cards)

    def _on_edit_card(self, card_id):
        # 找到现有数据
        cards = self.config_manager.get_cards()
        card_data = next((c for c in cards if c["id"] == card_id), None)
        if not card_data:
            return

        dialog = AddEditDialog(self, card_data)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_data = dialog.get_data()
            self.config_manager.update_card(card_id, new_data)
            QTimer.singleShot(0, self.reload_cards)

    def _on_delete_card(self, card_id):
        reply = self._show_message(QMessageBox.Icon.Question, "确认删除", "确定要删除此卡片吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.config_manager.delete_card(card_id)
            QTimer.singleShot(0, self.reload_cards)

    def _on_shrink(self):
        """缩回到悬浮球模式。"""
        if not self.isVisible() or self._shrink_animation is not None:
            return
        if self.isMinimized():
            self.hide()
            self._finish_shrink()
            return

        # 缩放窗口快照，避免主窗口的最小尺寸和布局限制动画。
        preview = QLabel(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint |
                         Qt.WindowType.WindowTransparentForInput |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        preview.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        preview.setPixmap(self.grab())
        preview.setScaledContents(True)
        start = self.geometry()
        preview.setGeometry(start)

        animation = QParallelAnimationGroup(preview)
        geometry = QPropertyAnimation(preview, b"geometry")
        geometry.setDuration(250)
        geometry.setStartValue(start)
        geometry.setEndValue(self.floating_ball.frameGeometry())
        geometry.setEasingCurve(QEasingCurve.Type.InOutCubic)
        animation.addAnimation(geometry)

        opacity = QPropertyAnimation(preview, b"windowOpacity")
        opacity.setDuration(250)
        opacity.setStartValue(1.0)
        opacity.setKeyValueAt(0.65, 1.0)
        opacity.setEndValue(0.0)
        animation.addAnimation(opacity)

        self._shrink_animation = animation
        animation.finished.connect(self._finish_shrink)
        preview.show()
        self.hide()
        animation.start()

    def _clear_shrink_animation(self):
        if self._shrink_animation is not None:
            animation = self._shrink_animation
            self._shrink_animation = None
            animation.stop()
            preview = animation.parent()
            preview.hide()
            preview.deleteLater()

    def _finish_shrink(self):
        self._clear_shrink_animation()
        self.floating_ball.show()
        self.floating_ball.raise_()
        if self.isMinimized():
            self.floating_ball.blink_for(5000)
        else:
            self.floating_ball.pulse()
            self.floating_ball.blink_for(1800)

    def _center_on_screen(self):
        """将主窗口居中移动到悬浮球所在屏幕（或当前屏幕）正中央。"""
        screen = None
        if hasattr(self, 'floating_ball') and self.floating_ball:
            screen = self.floating_ball.screen()
        if not screen:
            screen = self.screen()
        if not screen:
            from PyQt6.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            frame = self.frameGeometry()
            x = geo.left() + max(0, (geo.width() - frame.width()) // 2)
            y = geo.top() + max(0, (geo.height() - frame.height()) // 2)
            self.move(x, y)

    def _on_expand(self):
        """从系统托盘或悬浮球弹出主界面，并居中显示在屏幕中央。"""
        self._clear_shrink_animation()
        if self.floating_ball.isVisible():
            self.floating_ball.stop_blink()
            self.floating_ball.hide()
        
        self._center_on_screen()
        
        # 即使最小化在任务栏，也强制弹出并还原
        self.show()
        self.showNormal() # 确保从最小化状态恢复
        self.activateWindow()
        self.raise_()

    def _on_real_quit(self):
        """彻底退出程序。"""
        self._clear_shrink_animation()
        self.tray_icon.hide() # 显式隐藏托盘图标，防止在图标区域留下残留
        if hasattr(self, 'mouse_listener'):
            self.mouse_listener.stop()
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()

    def _check_for_updates(self):
        self.update_btn.setEnabled(False)
        self.update_btn.setText("检查中…")
        self.update_worker = UpdateWorker(parent=self)
        self.update_worker.finished_update.connect(self._on_update_result)
        self.update_worker.start()

    def _on_update_result(self, result):
        if result["kind"] == "error":
            self.update_btn.setEnabled(True)
            self.update_btn.setText("在线升级")
            self._show_message(QMessageBox.Icon.Warning, "在线升级", f"无法检查或下载更新，程序仍可正常使用。\n{result['message']}")
            return
        if result["kind"] == "manifest":
            manifest = result["manifest"]
            latest = manifest["version"]
            latest_parts = tuple(map(int, latest.split(".")))
            current_parts = tuple(map(int, APP_VERSION.split(".")))
            latest_parts += (0,) * (3 - len(latest_parts))
            current_parts += (0,) * (3 - len(current_parts))
            if latest_parts <= current_parts:
                self.update_btn.setEnabled(True)
                self.update_btn.setText("在线升级")
                self._show_message(QMessageBox.Icon.Information, "在线升级", f"当前版本 {APP_VERSION} 已是最新版本。")
                return
            notes = "\n".join(f"• {line}" for line in manifest.get("release_notes", [])) or "（此版本未提供更新说明）"
            answer = self._show_message(QMessageBox.Icon.Question, "发现新版本", f"当前版本：{APP_VERSION}\n最新版本：{latest}\n\n更新内容：\n{notes}\n\n下载并校验更新包？", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                self.update_btn.setEnabled(True)
                self.update_btn.setText("在线升级")
                return
            self.update_btn.setText("下载中 0%")
            self.update_worker = UpdateWorker(download=True, package_info=result, parent=self)
            self.update_worker.progress.connect(lambda value: self.update_btn.setText(f"下载中 {value}%"))
            self.update_worker.finished_update.connect(self._on_update_result)
            self.update_worker.start()
            return
        self.update_btn.setEnabled(True)
        self.update_btn.setText("在线升级")
        entry = os.path.basename(sys.executable) if getattr(sys, "frozen", False) else f"快捷卡片启动器{result['version']}.exe"
        if not getattr(sys, "frozen", False):
            self._show_message(QMessageBox.Icon.Information, "更新包已验证", f"版本 {result['version']} 已下载并通过 SHA-256 校验。\n\n文件位置：\n{result['path']}\n\n开发运行模式不能自动替换程序；打包版会在退出后由辅助更新程序安装。")
            return

        answer = self._show_message(
            QMessageBox.Icon.Question,
            "更新包已验证",
            f"版本 {result['version']} 已下载并通过 SHA-256 校验。\n\n"
            f"现在关闭并重启程序以完成安装吗？\n"
            f"程序目录中的 config/settings.json 和用户卡片会保留。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            helper_source = os.path.join(getattr(sys, "_MEIPASS", ""), "快捷卡片更新助手.exe")
            if not os.path.isfile(helper_source):
                raise FileNotFoundError("当前程序包没有内置辅助更新程序，请先安装包含辅助更新程序的新版。")
            helper_dir = tempfile.mkdtemp(prefix="quickcard-updater-")
            helper_path = os.path.join(helper_dir, "快捷卡片更新助手.exe")
            shutil.copy2(helper_source, helper_path)
            marker_path = os.path.join(helper_dir, f"started-{uuid.uuid4().hex}.json")
            subprocess.Popen(
                [
                    helper_path,
                    "--wait-pid", str(os.getpid()),
                    "--target", sys.executable,
                    "--package", result["path"],
                    "--startup-marker", marker_path,
                ],
                cwd=os.path.dirname(sys.executable),
                creationflags=getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
                close_fds=True,
            )
        except Exception as error:
            self._show_message(QMessageBox.Icon.Critical, "无法启动辅助更新程序", f"更新包已验证，但自动安装未启动。\n{error}\n\n已下载的文件仍在：\n{result['path']}")
            return

        self.update_btn.setEnabled(False)
        self.update_btn.setText("正在退出并安装…")
        self._on_real_quit()

    def closeEvent(self, event):
        """拦截关闭事件，改为隐藏并弹出悬浮球。"""
        if self.tray_icon.isVisible():
            event.ignore()
            self._on_shrink()
        else:
            event.accept()


    def showEvent(self, event):
        """窗口显示时强制刷新布局。"""
        super().showEvent(event)
        # 强制容器及其布局重新计算几何尺寸
        self.container.adjustSize()
        self.flow_layout.invalidate()
        self.container.update()

    def changeEvent(self, event):
        """处理窗口状态改变事件。"""
        from PyQt6.QtCore import QEvent
        if event.type() == QEvent.Type.WindowStateChange:
            if self.isMinimized():
                # 窗口最小化时，显示悬浮球并隐藏主窗口
                QTimer.singleShot(0, self._on_shrink)
        super().changeEvent(event)

    def _on_theme_changed(self, theme_name):
        self.config_manager.set_theme(theme_name)
        self._apply_theme(theme_name)
        self.reload_cards()

    def _show_message(self, icon, title, message, buttons=QMessageBox.StandardButton.Ok):
        dialog = QDialog(self)
        dialog.setObjectName("app_message_dialog")
        dialog.setWindowTitle(title)
        dialog.setMinimumWidth(480)
        dialog.setStyleSheet("""
            QDialog#app_message_dialog { background: #142238; color: #eaf1ff; border: 1px solid #334d6d; }
            QDialog#app_message_dialog QLabel { color: #eaf1ff; background: transparent; }
            QDialog#app_message_dialog QPushButton {
                background: #304968; color: #f2f6ff; border: 1px solid #526c8b;
                border-radius: 6px; min-width: 72px; min-height: 26px; padding: 4px 12px;
            }
            QDialog#app_message_dialog QPushButton:hover { background: #3c587a; }
        """)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(14)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)
        icon_label = QLabel()
        icon_pixmaps = {
            QMessageBox.Icon.Information: QStyle.StandardPixmap.SP_MessageBoxInformation,
            QMessageBox.Icon.Warning: QStyle.StandardPixmap.SP_MessageBoxWarning,
            QMessageBox.Icon.Critical: QStyle.StandardPixmap.SP_MessageBoxCritical,
            QMessageBox.Icon.Question: QStyle.StandardPixmap.SP_MessageBoxQuestion,
        }
        if icon in icon_pixmaps:
            icon_label.setPixmap(self.style().standardIcon(icon_pixmaps[icon]).pixmap(32, 32))
        icon_label.setFixedSize(36, 36)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        text_label = QLabel(message)
        text_label.setWordWrap(True)
        text_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        text_label.setMinimumWidth(390)
        text_label.setMaximumWidth(620)
        content_layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        content_layout.addWidget(text_label, 1)
        layout.addLayout(content_layout)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton(int(buttons)))
        button_box.setCenterButtons(False)
        button_box.clicked.connect(lambda button: dialog.done(button_box.standardButton(button).value))
        layout.addWidget(button_box, 0, Qt.AlignmentFlag.AlignRight)
        return dialog.exec()

    def _apply_theme(self, theme_name):
        self.toolbar_panel.setProperty("starlight", theme_name == ThemeManager.STARLIGHT)
        margins = {
            ThemeManager.INDUSTRIAL_METAL: (20, 8, 20, 24),
            ThemeManager.STARLIGHT: (10, 8, 10, 24),
        }.get(theme_name, (10, 8, 10, 10))
        self.centralWidget().layout().setContentsMargins(*margins)
        qss = ThemeManager.get_style_sheet(theme_name)
        self.setStyleSheet(qss)

    def _trigger_ripple(self):
        """触发定位水波纹"""
        from PyQt6.QtGui import QCursor
        pos = QCursor.pos()
        self.ripple_widget.show_ripple(pos)

    def _toggle_mouse_locator(self):
        """找鼠标功能开关控制"""
        enabled = self.mouse_btn.isChecked()
        self.config_manager.set_find_mouse_enabled(enabled)
        if enabled:
            self.mouse_listener.start()
            # 延迟100ms展示以确保状态改变被处理
            QTimer.singleShot(100, self._trigger_ripple)
        else:
            self.mouse_listener.stop()

    def _is_supported_external_drop(self, mime_data) -> bool:
        if mime_data.hasUrls():
            return True
        if mime_data.hasText():
            text = mime_data.text().strip().lower()
            return text.startswith("http://") or text.startswith("https://")
        return False

    def dragEnterEvent(self, event):
        mime_data = event.mimeData()
        if mime_data.hasFormat("application/x-card-id"):
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
            return
        if self._is_supported_external_drop(mime_data):
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        mime_data = event.mimeData()
        if mime_data.hasFormat("application/x-card-id"):
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
            return
        if self._is_supported_external_drop(mime_data):
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event):
        mime_data = event.mimeData()
        if mime_data.hasFormat("application/x-card-id"):
            dragged_id = bytes(mime_data.data("application/x-card-id")).decode("utf-8", errors="ignore")
            if dragged_id:
                drop_pos = self.container.mapFrom(self, event.position().toPoint())
                target_index = self._find_drop_card_index(drop_pos)
                if target_index is not None:
                    self.config_manager.reorder_card(dragged_id, target_index)
                    self.reload_cards()
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
            return

        prefill_items = self._extract_drop_items(mime_data)
        if prefill_items:
            event.acceptProposedAction()
            for item_data in prefill_items:
                dialog = AddEditDialog(self, card_data=item_data)
                if dialog.exec():
                    new_card = dialog.get_data()
                    new_card["id"] = str(uuid.uuid4())
                    self.config_manager.add_card(new_card)
                    self.reload_cards()
            return

        super().dropEvent(event)

    def _find_drop_card_index(self, container_pos):
        count = self.flow_layout.count()
        if count == 0:
            return None
        for i in range(count):
            widget = self.flow_layout.itemAt(i).widget()
            if widget and widget.geometry().contains(container_pos):
                return i
        # 未直接落在某张卡片上时，按距离最近的卡片中心确定插入位置
        best_index = count - 1
        best_dist = float("inf")
        for i in range(count):
            widget = self.flow_layout.itemAt(i).widget()
            if widget:
                center = widget.geometry().center()
                dist = (center.x() - container_pos.x()) ** 2 + (center.y() - container_pos.y()) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_index = i
        return best_index

    def _extract_drop_items(self, mime_data):
        items = []
        if mime_data.hasUrls():
            for url in mime_data.urls():
                if url.isLocalFile():
                    path = url.toLocalFile()
                    if os.path.isdir(path):
                        title = os.path.basename(os.path.normpath(path)) or path
                        items.append({
                            "title": title,
                            "type": "folder",
                            "payload": {"path": path},
                        })
                    else:
                        title = os.path.splitext(os.path.basename(path))[0] or os.path.basename(path)
                        items.append({
                            "title": title,
                            "type": "file",
                            "payload": {"path": path},
                        })
                else:
                    url_str = url.toString().strip()
                    if url_str:
                        title = url.host() or url_str
                        items.append({
                            "title": title,
                            "type": "url",
                            "payload": {"url": url_str},
                        })
        elif mime_data.hasText():
            text = mime_data.text().strip()
            if text.lower().startswith(("http://", "https://")):
                from PyQt6.QtCore import QUrl
                parsed = QUrl(text)
                items.append({
                    "title": parsed.host() or text,
                    "type": "url",
                    "payload": {"url": text},
                })
        return items
