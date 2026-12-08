import sys
import time
from PyQt6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QCursor, QIcon, QAction, QRadialGradient, QBrush
from pynput import keyboard

class HotkeySignaler(QObject):
    ripple_signal = pyqtSignal()

class RippleWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.max_radius = 300
        self.resize(self.max_radius * 2, self.max_radius * 2)
        
        self.radius = 0
        self.opacity = 255
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        
        self.is_animating = False
        self.ripples = [] # List of dicts: {'radius': r, 'opacity': o, 'color': c}

    def show_ripple(self, pos):
        # Center the widget on the mouse cursor
        self.move(pos.x() - self.max_radius, pos.y() - self.max_radius)
        
        # Initialize a new set of ripples
        self.ripples = [
            {'radius': 0, 'opacity': 255, 'color': QColor(0, 255, 255)},    # Cyan
            {'radius': -20, 'opacity': 255, 'color': QColor(0, 150, 255)},  # Light Blue
            {'radius': -40, 'opacity': 255, 'color': QColor(255, 0, 255)}   # Magenta
        ]
        
        self.is_animating = True
        self.show()
        self.timer.start(16) # ~60fps

    def update_animation(self):
        if not self.is_animating:
            return
            
        all_done = True
        for ripple in self.ripples:
            ripple['radius'] += 4
            if ripple['radius'] > 0:
                ripple['opacity'] = max(0, ripple['opacity'] - 5)
            
            if ripple['opacity'] > 0:
                all_done = False
                
        if all_done:
            self.is_animating = False
            self.timer.stop()
            self.hide()
            
        self.update()

    def paintEvent(self, event):
        if not self.is_animating:
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        for ripple in self.ripples:
            r = ripple['radius']
            if r > 0:
                alpha = ripple['opacity']
                
                # Draw thick glowing borders
                color = ripple['color']
                color.setAlpha(alpha)
                pen = QPen(color)
                pen.setWidth(4)
                painter.setPen(pen)
                
                # Draw filled gradient
                gradient = QRadialGradient(self.max_radius, self.max_radius, r)
                fill_color = QColor(color)
                fill_color.setAlpha(int(alpha * 0.3))
                gradient.setColorAt(0, Qt.GlobalColor.transparent)
                gradient.setColorAt(0.8, fill_color)
                gradient.setColorAt(1, color)
                painter.setBrush(QBrush(gradient))
                
                painter.drawEllipse(QRectF(
                    self.max_radius - r, 
                    self.max_radius - r, 
                    r * 2, 
                    r * 2
                ))

class MouseLocator(QApplication):
    def __init__(self, argv):
        super().__init__(argv)
        self.setQuitOnLastWindowClosed(False)
        
        self.ripple_widget = RippleWidget()
        
        self.signaler = HotkeySignaler()
        self.signaler.ripple_signal.connect(self.trigger_ripple)
        
        self.last_ctrl_time = 0
        self.listener = keyboard.Listener(on_press=self.on_press)
        self.listener.start()
        
        self.setup_tray_icon()

    def setup_tray_icon(self):
        # Create a simple icon programmatically if none exists
        # But here we just use a default icon or an empty one
        self.tray_icon = QSystemTrayIcon(self)
        
        # Creating a temporary icon using QPainter to avoid missing file errors
        from PyQt6.QtGui import QPixmap
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(QColor(0, 150, 255)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, 24, 24)
        painter.end()
        
        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("找鼠标 (双击右侧Ctrl)")
        
        menu = QMenu()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.show()
        
        # Notify user
        self.tray_icon.showMessage(
            "找鼠标已启动", 
            "双击右侧 Ctrl 键即可显示鼠标位置。",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )

    def on_press(self, key):
        if key == keyboard.Key.ctrl_r:
            current_time = time.time()
            if current_time - self.last_ctrl_time < 0.4:  # 400ms double click threshold
                self.signaler.ripple_signal.emit()
                self.last_ctrl_time = 0  # reset
            else:
                self.last_ctrl_time = current_time

    def trigger_ripple(self):
        pos = QCursor.pos()
        self.ripple_widget.show_ripple(pos)
        
    def quit_app(self):
        self.listener.stop()
        self.quit()

if __name__ == '__main__':
    app = MouseLocator(sys.argv)
    sys.exit(app.exec())
