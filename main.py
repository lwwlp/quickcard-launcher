import sys
import os
import ctypes

# 将项目根目录添加到 python 路径，确保导入正常
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QLockFile, QDir
from PyQt6.QtGui import QIcon
from src.ui.main_window import MainWindow

def main():
    # 强制 Windows 任务栏显示正确图标
    myappid = 'com.quickcard.launcher.1.1' # 随意但唯一的 ID
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

    app = QApplication(sys.argv)
    
    # 设置全局程序图标（影响任务栏和所有窗口）
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    app.setWindowIcon(QIcon(icon_path))
    
    # 单实例保护
    lock_file_path = os.path.join(QDir.tempPath(), "quickcard_launcher.lock")
    lock_file = QLockFile(lock_file_path)
    if not lock_file.tryLock(100):
        # 保持静默退出或简单提示，避免图2中出现的由于多次启动残留多个残留（虽然托盘在退出时会清理，但这种方式最稳妥）
        sys.exit(0)
    
    # 全量暗色风格样式表（黑金/极简深邃）
    app.setStyleSheet("""
        QMainWindow, QDialog {
            background-color: #0a0a0a;
            color: #d4af37;
        }
        QLabel {
            color: #d4af37;
            font-family: 'Microsoft YaHei', sans-serif;
        }
        QLineEdit, QComboBox {
            background-color: #1a1a1a;
            color: #ecf0f1;
            border: 1px solid #333;
            border-radius: 4px;
            padding: 5px;
            selection-background-color: #d4af37;
        }
        QComboBox::drop-down {
            border: none;
        }
        QComboBox QAbstractItemView {
            background-color: #1a1a1a;
            color: #ecf0f1;
            selection-background-color: #d4af37;
            outline: none;
        }
        QPushButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c2c2c, stop:1 #1a1a1a);
            color: #d4af37;
            border: 1px solid #d4af37;
            border-radius: 4px;
            padding: 6px 16px;
            font-weight: bold;
        }
        QPushButton:hover {
            background: #d4af37;
            color: #000;
        }
        QScrollArea {
            border: none;
            background-color: #050505; /* 确保底部背景也是黑的 */
        }
        QScrollArea > QWidget > QWidget {
            background-color: transparent; /* 视口透明 */
        }
        QWidget#container {
            background: qradialgradient(cx:0.5, cy:0.5, radius:0.8, fx:0.5, fy:0.5, stop:0 #1a1a1a, stop:1 #0a0a0a);
            border: 1px solid rgba(212, 175, 55, 0.3); /* 柔和的金色边框 */
            border-radius: 12px;
        }
        QScrollBar:vertical {
            border: none;
            background: #0a0a0a;
            width: 8px;
        }
        QScrollBar::handle:vertical {
            background: #333;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical:hover {
            background: #d4af37;
        }
    """)
    
    window = MainWindow()
    window.show()
    if "--quickcard-update-started" in sys.argv:
        try:
            marker_index = sys.argv.index("--quickcard-update-started") + 1
            marker_path = sys.argv[marker_index]
            with open(marker_path, "w", encoding="utf-8") as marker_file:
                marker_file.write(f"{os.getpid()}\n")
        except (IndexError, OSError):
            pass
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
