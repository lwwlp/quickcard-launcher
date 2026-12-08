import time
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QRadialGradient, QBrush
from pynput import keyboard

class HotkeySignaler(QObject):
    """跨线程信号传递器，用于在监听线程中双击 Ctrl 时向 Qt 主线程发送通知。"""
    ripple_signal = pyqtSignal()

class RippleWidget(QWidget):
    """无边框、鼠标穿透的透明水波纹动画窗口。"""
    def __init__(self):
        super().__init__()
        # 设置无边框、置顶、工具窗口属性，并且鼠标事件可穿透
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.max_radius = 300
        self.resize(self.max_radius * 2, self.max_radius * 2)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        
        self.is_animating = False
        self.ripples = []  # 保存多个波纹环的状态：{'radius': r, 'opacity': o, 'color': c}

    def show_ripple(self, pos):
        """在指定的屏幕绝对坐标处播放水波纹动画。"""
        # 将窗口中心定位到鼠标位置
        self.move(pos.x() - self.max_radius, pos.y() - self.max_radius)
        
        # 初始化三种颜色的波纹环以产生炫丽的色彩叠加效果
        self.ripples = [
            {'radius': 0, 'opacity': 255, 'color': QColor(0, 255, 255)},    # 蓝绿色
            {'radius': -20, 'opacity': 255, 'color': QColor(0, 150, 255)},  # 浅蓝色
            {'radius': -40, 'opacity': 255, 'color': QColor(255, 0, 255)}   # 洋红色
        ]
        
        self.is_animating = True
        self.show()
        self.raise_()
        self.timer.start(16)  # 约 60fps 刷新

    def update_animation(self):
        if not self.is_animating:
            return
            
        all_done = True
        for ripple in self.ripples:
            ripple['radius'] += 4
            if ripple['radius'] > 0:
                # 渐隐效果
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
                
                # 绘制发光的厚边框
                color = ripple['color']
                color.setAlpha(alpha)
                pen = QPen(color)
                pen.setWidth(4)
                painter.setPen(pen)
                
                # 绘制辐射渐变填充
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

class MouseListenerManager:
    """键盘监听管理器，在后台线程中运行键盘钩子，捕捉双击右侧 Ctrl 键。"""
    def __init__(self, on_trigger_callback):
        self.on_trigger_callback = on_trigger_callback
        self.signaler = HotkeySignaler()
        self.signaler.ripple_signal.connect(self.on_trigger_callback)
        self.listener = None
        self.last_ctrl_time = 0
        self.is_running = False

    def on_press(self, key):
        try:
            if key == keyboard.Key.ctrl_r:
                current_time = time.time()
                # 400ms 双击阈值
                if current_time - self.last_ctrl_time < 0.4:
                    self.signaler.ripple_signal.emit()
                    self.last_ctrl_time = 0
                else:
                    self.last_ctrl_time = current_time
        except Exception as e:
            print(f"Error in keyboard hook: {e}")

    def start(self):
        """开启全局键盘钩子监听。"""
        if not self.is_running:
            self.listener = keyboard.Listener(on_press=self.on_press)
            self.listener.daemon = True  # 设为守护线程，确保随主程序一同结束
            self.listener.start()
            self.is_running = True
            print("Mouse locator global keyboard listener started.")

    def stop(self):
        """停止全局键盘钩子监听。"""
        if self.is_running and self.listener:
            try:
                self.listener.stop()
            except Exception as e:
                print(f"Error stopping keyboard listener: {e}")
            self.listener = None
            self.is_running = False
            print("Mouse locator global keyboard listener stopped.")
