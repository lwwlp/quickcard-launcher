import os
from PyQt6.QtWidgets import QLayout, QSizePolicy, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGraphicsDropShadowEffect, QMenu
from PyQt6.QtCore import Qt, QEvent, QRect, QRectF, QPoint, QPointF, QSize, pyqtSignal, QPropertyAnimation, QEasingCurve, QVariantAnimation, QAbstractAnimation, QDir, QTimer
from PyQt6.QtGui import QPainter, QPainterPath, QRadialGradient, QLinearGradient, QColor, QPen, QBrush, QPixmap, QIcon, QFont, QFontMetrics
from src.ui.themes import ThemeManager

class FlowLayout(QLayout):
    """自定义流式布局，当控件宽度超出容器时自动换行。"""
    def __init__(self, parent=None, margin=0, spacing=-1):
        super(FlowLayout, self).__init__(parent)
        if parent is not None:
            self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)
        self.itemList = []

    # Remove __del__ to avoid RuntimeError during GC as Qt handles child deletion

    def addItem(self, item):
        self.itemList.append(item)
        self.invalidate() # 强制标记布局过期

    def count(self):
        return len(self.itemList)

    def itemAt(self, index):
        if 0 <= index < len(self.itemList):
            return self.itemList[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self.itemList):
            item = self.itemList.pop(index)
            self.invalidate()
            return item
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        height = self.doLayout(QRect(0, 0, width, 0), True)
        return height

    def setGeometry(self, rect):
        super(FlowLayout, self).setGeometry(rect)
        self.doLayout(self.contentsRect(), False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self.itemList:
            size = size.expandedTo(item.minimumSize())
        left, top, right, bottom = self.getContentsMargins()
        size += QSize(left + right, top + bottom)
        return size

    def doLayout(self, rect, testOnly):
        # 使用 contentsRect 传入的 rect，其 x() and y() 已经包含了 margins
        left, top, right, bottom = self.getContentsMargins()
        x = rect.x()
        y = rect.y()
        lineHeight = 0
        
        # 存储当前行的项，以便后续进行居中处理
        rowItems = []
        
        def layoutRow(items, currentY, currentLineHeight):
            if not items:
                return
            
            # 计算当前行的总宽度（包括间距）
            totalRowWidth = sum(item.sizeHint().width() for item in items) + (len(items) - 1) * self.spacing()
            # 计算居中偏移量
            rowOffsetX = max(0, (rect.width() - totalRowWidth) // 2)
            
            currentX = rect.x() + rowOffsetX
            for item in items:
                if not testOnly:
                    item.setGeometry(QRect(QPoint(currentX, currentY), item.sizeHint()))
                currentX += item.sizeHint().width() + self.spacing()

        for item in self.itemList:
            wid = item.widget()
            if wid and wid.isHidden():
                continue
                
            spaceX = self.spacing()
            spaceY = self.spacing()
            
            # 换行条件：不是首项，且宽度超出容器，且容器宽度非 0
            if x != rect.x() and rect.width() > 0 and x + item.sizeHint().width() > rect.right():
                # 先布局上一行（居中）
                layoutRow(rowItems, y, lineHeight)
                
                # 开始新的一行
                y = y + lineHeight + spaceY
                x = rect.x()
                lineHeight = 0
                rowItems = []

            rowItems.append(item)
            x += item.sizeHint().width() + spaceX
            lineHeight = max(lineHeight, item.sizeHint().height())

        # 布局最后一行
        layoutRow(rowItems, y, lineHeight)

        return y + lineHeight + bottom - rect.top()


class _GlassCardSurface(QFrame):
    corner_radius = 16

    def __init__(self, parent):
        super().__init__(parent)
        self.glow_color = QColor(Qt.GlobalColor.white)
        self._pointer = QPointF()
        self._glow = QVariantAnimation(self)
        self._glow.setStartValue(0.0)
        self._glow.setEndValue(0.0)
        self._glow.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._glow.valueChanged.connect(self.update)
        self._border_phase = 0.0
        self._border_anim = QVariantAnimation(self)
        self._border_anim.setDuration(1800)
        self._border_anim.setStartValue(0.0)
        self._border_anim.setEndValue(1.0)
        self._border_anim.setLoopCount(-1)
        self._border_anim.valueChanged.connect(self._set_border_phase)

    def _set_border_phase(self, value):
        self._border_phase = float(value)
        self.update()

    def set_border_flow(self, visible):
        if visible:
            if self._border_anim.state() != QAbstractAnimation.State.Running:
                self._border_anim.start()
        else:
            self._border_anim.stop()
            self._border_phase = 0.0
            self.update()

    def move_glow(self, position):
        self._pointer = position
        self.update()

    def fade_glow(self, visible):
        level = self._glow.currentValue()
        self._glow.stop()
        self._glow.setDuration(140 if visible else 220)
        self._glow.setStartValue(level)
        self._glow.setEndValue(1.0 if visible else 0.0)
        self._glow.start()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QPainterPath()
        bounds = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = self.corner_radius - 1
        shape.addRoundedRect(bounds, radius, radius)

        strength = self._glow.currentValue()
        if strength > 0:
            center = self._pointer - QPointF(self.pos())
            glow = QRadialGradient(center, self.height() * 0.55)
            color = QColor(self.glow_color)
            color.setAlphaF(0.22 * strength)
            glow.setColorAt(0.0, color)
            color.setAlphaF(0.08 * strength)
            glow.setColorAt(0.55, color)
            color.setAlphaF(0.0)
            glow.setColorAt(1.0, color)
            painter.fillPath(shape, QBrush(glow))

        # 沿圆角边缘绘制短暂移动的高亮弧段。
        phase = self._border_phase
        perimeter = 2 * (bounds.width() + bounds.height() - 4 * radius) + 2 * 3.14159 * radius
        span = perimeter * 0.24
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(QColor(255, 255, 255, 225), 2.5)
        pen.setStyle(Qt.PenStyle.CustomDashLine)
        pen.setDashPattern([max(1.0, span / 2.5), max(1.0, (perimeter - span) / 2.5)])
        pen.setDashOffset(-phase * perimeter / 2.5)
        painter.setPen(pen)
        painter.drawPath(shape)


class CardTypeIcon(QWidget):
    """Transparent gold brushed-steel outline icon for each card action type."""

    def __init__(self, card_type, parent=None):
        super().__init__(parent)
        self.card_type = card_type
        self.setFixedSize(30, 30)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAccessibleName({"folder": "文件夹图标", "file": "文件图标", "url": "网址图标", "combination": "组合卡片图标"}.get(card_type, "卡片图标"))

    @staticmethod
    def _stroke(painter, path, width=2.0):
        """Layer brushed gold-metal strokes without filling the icon interiors."""
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(45, 32, 12, 205), width + 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)

        brushed_gold = QLinearGradient(0, 0, 0, 30)
        brushed_gold.setColorAt(0.00, QColor("#9A7128"))
        brushed_gold.setColorAt(0.16, QColor("#F5D982"))
        brushed_gold.setColorAt(0.31, QColor("#B58A3A"))
        brushed_gold.setColorAt(0.46, QColor("#FFF0B4"))
        brushed_gold.setColorAt(0.55, QColor("#98702A"))
        brushed_gold.setColorAt(0.72, QColor("#E8C56F"))
        brushed_gold.setColorAt(0.86, QColor("#A77D31"))
        brushed_gold.setColorAt(1.00, QColor("#F4D98B"))
        painter.setPen(QPen(QBrush(brushed_gold), width + 0.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)
        painter.setPen(QPen(QColor(255, 242, 194, 175), max(0.55, width * 0.22), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate((self.width() - 30) / 2, (self.height() - 30) / 2)

        if self.card_type == "folder":
            folder = QPainterPath(QPointF(3.5, 8.0))
            folder.lineTo(11.3, 8.0)
            folder.quadTo(13.0, 8.0, 14.3, 10.0)
            folder.lineTo(16.0, 11.4)
            folder.lineTo(25.5, 11.4)
            folder.quadTo(27.8, 11.4, 27.5, 13.8)
            folder.lineTo(26.0, 24.4)
            folder.quadTo(25.8, 26.4, 23.5, 26.4)
            folder.lineTo(5.0, 26.4)
            folder.quadTo(2.6, 26.4, 2.8, 24.0)
            folder.closeSubpath()
            self._stroke(painter, folder, 2.1)
            tab_glint = QPainterPath(QPointF(5.0, 10.1))
            tab_glint.lineTo(11.0, 10.1)
            self._stroke(painter, tab_glint, 0.9)

        elif self.card_type == "url":
            globe = QPainterPath()
            globe.addEllipse(QRectF(3.3, 3.3, 23.4, 23.4))
            self._stroke(painter, globe, 1.6)

            longitude = QPainterPath(QPointF(15.0, 3.9))
            longitude.cubicTo(7.8, 8.4, 7.8, 21.6, 15.0, 26.1)
            longitude.cubicTo(22.2, 21.6, 22.2, 8.4, 15.0, 3.9)
            equator = QPainterPath(QPointF(4.2, 15.0))
            equator.cubicTo(9.4, 13.5, 20.6, 13.5, 25.8, 15.0)
            north = QPainterPath(QPointF(6.0, 10.0))
            north.cubicTo(10.8, 12.0, 19.2, 12.0, 24.0, 10.0)
            south = QPainterPath(QPointF(6.0, 20.0))
            south.cubicTo(10.8, 18.0, 19.2, 18.0, 24.0, 20.0)
            painter.save()
            painter.setClipPath(globe)
            self._stroke(painter, longitude, 1.2)
            self._stroke(painter, equator, 1.0)
            self._stroke(painter, north, 0.8)
            self._stroke(painter, south, 0.8)
            painter.restore()
            painter.save()
            painter.translate(23.0, 22.5)
            painter.rotate(-38)
            link_left = QPainterPath()
            link_left.addRoundedRect(QRectF(-5.5, -2.0, 7.0, 4.0), 1.8, 1.8)
            link_right = QPainterPath()
            link_right.addRoundedRect(QRectF(-0.5, -2.0, 7.0, 4.0), 1.8, 1.8)
            self._stroke(painter, link_left, 0.9)
            self._stroke(painter, link_right, 0.9)
            painter.restore()

        elif self.card_type == "combination":
            # Three ordered action cards, matching the approved gold combo icon.
            def tile(x, y, kind):
                card = QPainterPath(QPointF(x + 2, y))
                card.lineTo(x + 11, y)
                card.quadTo(x + 13, y, x + 13, y + 2)
                card.lineTo(x + 13, y + 12)
                card.quadTo(x + 13, y + 14, x + 11, y + 14)
                card.lineTo(x + 2, y + 14)
                card.quadTo(x, y + 14, x, y + 12)
                card.lineTo(x, y + 2)
                card.quadTo(x, y, x + 2, y)
                card.closeSubpath()
                self._stroke(painter, card, 1.15)
                if kind == "file":
                    page = QPainterPath(QPointF(x + 3.7, y + 3))
                    page.lineTo(x + 7.5, y + 3)
                    page.lineTo(x + 10, y + 5.5)
                    page.lineTo(x + 10, y + 11)
                    page.lineTo(x + 3.7, y + 11)
                    page.closeSubpath()
                    self._stroke(painter, page, 0.9)
                    for yy, length in ((7.5, 4.5), (9.5, 4.5)):
                        line = QPainterPath(QPointF(x + 4.5, y + yy))
                        line.lineTo(x + 4.5 + length, y + yy)
                        self._stroke(painter, line, 0.8)
                elif kind == "url":
                    globe = QPainterPath()
                    globe.addEllipse(QRectF(x + 2.7, y + 2.7, 8.6, 8.6))
                    self._stroke(painter, globe, 0.85)
                    meridian = QPainterPath(QPointF(x + 7, y + 2.9))
                    meridian.cubicTo(x + 4.2, y + 5, x + 4.2, y + 9, x + 7, y + 11.1)
                    meridian.cubicTo(x + 9.8, y + 9, x + 9.8, y + 5, x + 7, y + 2.9)
                    equator = QPainterPath(QPointF(x + 3, y + 7))
                    equator.cubicTo(x + 5, y + 6.4, x + 9, y + 6.4, x + 11, y + 7)
                    painter.save()
                    painter.setClipPath(globe)
                    self._stroke(painter, meridian, 0.7)
                    self._stroke(painter, equator, 0.65)
                    painter.restore()
                else:
                    folder = QPainterPath(QPointF(x + 2.2, y + 5))
                    folder.lineTo(x + 5.8, y + 5)
                    folder.lineTo(x + 7.1, y + 6.3)
                    folder.lineTo(x + 11.3, y + 6.3)
                    folder.lineTo(x + 10.5, y + 11)
                    folder.lineTo(x + 2.2, y + 11)
                    folder.closeSubpath()
                    self._stroke(painter, folder, 0.9)

            tile(1, 15, "file")
            tile(8, 8, "url")
            tile(15, 1, "folder")
            for start, end in (((4.8, 13.8), (7.2, 11.8)), ((12.0, 6.5), (14.3, 4.4))):
                arrow = QPainterPath(QPointF(*start))
                arrow.quadTo(start[0] + 0.5, start[1] - 2.3, end[0], end[1])
                self._stroke(painter, arrow, 0.95)
                head = QPainterPath(QPointF(end[0] - 1.4, end[1] + 0.1))
                head.lineTo(end[0], end[1])
                head.lineTo(end[0] - 0.3, end[1] + 1.5)
                self._stroke(painter, head, 0.9)

        else:
            sheet = QPainterPath(QPointF(7.0, 3.0))
            sheet.lineTo(18.0, 3.0)
            sheet.lineTo(25.5, 10.5)
            sheet.lineTo(25.5, 25.0)
            sheet.quadTo(25.5, 27.0, 23.5, 27.0)
            sheet.lineTo(7.0, 27.0)
            sheet.quadTo(5.0, 27.0, 5.0, 25.0)
            sheet.lineTo(5.0, 5.0)
            sheet.quadTo(5.0, 3.0, 7.0, 3.0)
            sheet.closeSubpath()
            self._stroke(painter, sheet, 1.8)
            folded_corner = QPainterPath(QPointF(18.0, 3.5))
            folded_corner.lineTo(18.0, 9.5)
            folded_corner.quadTo(18.0, 11.0, 19.5, 11.0)
            folded_corner.lineTo(25.0, 11.0)
            self._stroke(painter, folded_corner, 1.4)
            first_line = QPainterPath(QPointF(9.0, 16.0))
            first_line.lineTo(21.5, 16.0)
            second_line = QPainterPath(QPointF(9.0, 21.0))
            second_line.lineTo(20.0, 21.0)
            self._stroke(painter, first_line, 1.0)
            self._stroke(painter, second_line, 1.0)

        painter.end()


class CardWidget(QFrame):
    """美观的卡片组件。"""
    clicked = pyqtSignal(str)           # 发送卡片 ID
    edit_requested = pyqtSignal(str)    # 请求编辑数据
    delete_requested = pyqtSignal(str)  # 请求删除数据
    move_requested = pyqtSignal(str, int) # 请求移动位置 (ID, 方向)

    def __init__(self, card_data: dict, parent=None):
        super().__init__(parent)
        self.card_id = card_data.get("id")
        self.title = card_data.get("title", "未命名")
        self.card_type = card_data.get("type", "file")
        self.style_data = card_data.get("style", {})
        self._drag_start_pos = None
        self._is_dragging = False
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self._init_ui()
        self.set_theme("标准经典")

    def set_theme(self, theme_name):
        self._current_theme_name = theme_name
        if self.anim is not None:
            self.anim.stop()
        height = 92 if theme_name in (ThemeManager.INDUSTRIAL_METAL, ThemeManager.STARLIGHT) else 100
        self.setFixedSize(136, height)
        self.content_widget.setGeometry(self._resting_rect())
        self._apply_style()
        self._update_shadow()

    def _resting_rect(self):
        return self.rect().adjusted(5, 7, -5, -7)

    def _update_shadow(self):
        glow = self._glass_color()
        glow.setAlpha(145)
        self.shadow.setColor(glow)
        self.shadow.setBlurRadius(20)

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 内容容器居中，保留悬停动画所需的安全边距。
        self.content_widget = _GlassCardSurface(self)
        self.content_widget.setObjectName("card_content")
        
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setContentsMargins(10, 3, 10, 3)
        content_layout.setSpacing(1)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.type_icon = CardTypeIcon(self.card_type, self.content_widget)
        content_layout.addWidget(self.type_icon, 0, Qt.AlignmentFlag.AlignHCenter)
        
        self.title_label = QLabel(self.title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.title_label.setStyleSheet("font-weight: 800; font-size: 16px; color: #ffffff; background: transparent;")
        self._base_title_font = self.title_label.font()
        self._base_title_font.setBold(True)
        self._fit_title_font()
        
        content_layout.addWidget(self.title_label)

        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(15)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(5)
        self.shadow.setColor(Qt.GlobalColor.black)
        self.content_widget.setGraphicsEffect(self.shadow)

        self.anim = QPropertyAnimation(self.content_widget, b"geometry")
        self.anim.setDuration(100)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _fit_title_font(self):
        """Fit a title on one line when possible, keeping the full text visible."""
        if not hasattr(self, "title_label"):
            return

        available_width = max(1, self.content_widget.width() - 20)
        font = self._base_title_font
        for pixel_size in range(16, 8, -1):
            font.setPixelSize(pixel_size)
            if QFontMetrics(font).horizontalAdvance(self.title) <= available_width:
                self.title_label.setWordWrap(False)
                self.title_label.setFont(font)
                return

        font.setPixelSize(9)
        self.title_label.setWordWrap(True)
        self.title_label.setFont(font)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_title_font()

    def _glass_color(self):
        theme = ThemeManager.get_theme_config(self._current_theme_name)
        color = QColor(self.style_data.get("color") or "")
        return color if color.isValid() else QColor(theme["card"])

    def _apply_style(self):
        color = self._glass_color()
        highlight = color.lighter(180)
        self.content_widget.glow_color = highlight
        shade = color.darker(190)
        tint = f"{color.red()}, {color.green()}, {color.blue()}"
        rim = f"{highlight.red()}, {highlight.green()}, {highlight.blue()}"
        body = f"{shade.red()}, {shade.green()}, {shade.blue()}"
        border = f"border: 1px solid rgba({rim}, 0.88); border-top-color: rgba(255, 255, 255, 0.82);"
        if self._current_theme_name == ThemeManager.INDUSTRIAL_METAL:
            border = "border: 2px solid #a5b1bd; border-top-color: #e2e9f0; border-bottom-color: #748899;"
        self.content_widget.setStyleSheet(f"""
            QFrame#card_content {{
                background: qlineargradient(x1:0.15, y1:0, x2:0.48, y2:1,
                    stop:0 rgba(255, 255, 255, 0.80), stop:0.07 rgba({rim}, 0.79),
                    stop:0.26 rgba({tint}, 0.83), stop:0.40 rgba({body}, 0.92),
                    stop:0.76 rgba({body}, 0.89), stop:0.93 rgba({tint}, 0.80),
                    stop:1 rgba({rim}, 0.84));
                {border}
                border-radius: {self.content_widget.corner_radius}px;
            }}
            QFrame#card_content:hover {{
                border-color: rgba(255, 255, 255, 0.89);
            }}
        """)

    def event(self, event):
        if event.type() == QEvent.Type.HoverMove:
            self.content_widget.move_glow(event.position())
        return super().event(event)

    def enterEvent(self, event):
        if event is not None:
            self.content_widget.move_glow(event.position())
            self.content_widget.fade_glow(True)
        self.content_widget.set_border_flow(True)

    def leaveEvent(self, event):
        self.content_widget.fade_glow(False)
        self.content_widget.set_border_flow(False)
        self._update_shadow()
        self.shadow.setYOffset(5)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.position().toPoint()
            self._is_dragging = False
            self.anim.stop()
            self.anim.setStartValue(self.content_widget.geometry())
            # 按压时轻微收缩，保持在外层安全边距内。
            self.anim.setEndValue(self._resting_rect().adjusted(1, 1, -1, -1))
            self.anim.start()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._drag_start_pos is not None:
            from PyQt6.QtWidgets import QApplication
            from PyQt6.QtGui import QDrag, QPixmap
            from PyQt6.QtCore import QMimeData
            if (event.position().toPoint() - self._drag_start_pos).manhattanLength() >= QApplication.startDragDistance():
                self._is_dragging = True
                drag = QDrag(self)
                mime_data = QMimeData()
                mime_data.setData("application/x-card-id", (self.card_id or "").encode("utf-8"))
                drag.setMimeData(mime_data)

                pixmap = self.content_widget.grab()
                drag.setPixmap(pixmap)
                drag.setHotSpot(event.position().toPoint())
                drag.exec(Qt.DropAction.MoveAction)
                self._drag_start_pos = None
                self.leaveEvent(None)
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            was_dragging = self._is_dragging
            self._drag_start_pos = None
            self._is_dragging = False
            # 手动触发进入状态动画
            self.enterEvent(None)
            if not was_dragging:
                self.clicked.emit(self.card_id)
        super().mouseReleaseEvent(event)
    
    def contextMenuEvent(self, event):
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        move_up = menu.addAction("向前移动")
        move_down = menu.addAction("向后移动")
        menu.addSeparator()
        edit_action = menu.addAction("编辑")
        delete_action = menu.addAction("删除")
        
        action = menu.exec(event.globalPos())
        if action == move_up:
            self.move_requested.emit(self.card_id, -1)
        elif action == move_down:
            self.move_requested.emit(self.card_id, 1)
        elif action == edit_action:
            self.edit_requested.emit(self.card_id)
        elif action == delete_action:
            self.delete_requested.emit(self.card_id)

class FloatingWidget(QWidget):
    """始终置顶的悬浮球小图。"""
    doubleClicked = pyqtSignal()
    showRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.size_px = 64 # 稍微调小一点，图标通常更紧凑
        self.setFixedSize(self.size_px + 10, self.size_px + 10) 
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        
        self._drag_pos = QPoint()
        self._is_dragging = False
        self._pulse_animation = QVariantAnimation(self)
        self._pulse_animation.setDuration(180)
        self._pulse_animation.setStartValue(1.0)
        self._pulse_animation.setKeyValueAt(0.4, 1.14)
        self._pulse_animation.setEndValue(1.0)
        self._pulse_animation.valueChanged.connect(self.update)
        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(300)
        self._blink_timer.timeout.connect(self._toggle_blink)
        self._blink_remaining_ms = 0
        self._blink_dimmed = False
        
        # 加载图标
        import os
        icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "111.png")
        self.pixmap = QPixmap(icon_path).scaled(self.size_px, self.size_px, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

    def _on_color_changed(self, value):
        self._text_color = value
        self.update()

    def pulse(self):
        """轻微放大并还原悬浮球图标。"""
        self._pulse_animation.start()

    def blink_for(self, duration_ms=5000):
        """短暂闪烁悬浮球，提示启动器已收起到此处。"""
        self._blink_timer.stop()
        self._blink_remaining_ms = duration_ms
        self._blink_dimmed = False
        self.setWindowOpacity(1.0)
        self._blink_timer.start()

    def stop_blink(self):
        self._blink_timer.stop()
        self._blink_remaining_ms = 0
        self._blink_dimmed = False
        self.setWindowOpacity(1.0)

    def _toggle_blink(self):
        self._blink_remaining_ms -= self._blink_timer.interval()
        self._blink_dimmed = not self._blink_dimmed
        self.setWindowOpacity(0.25 if self._blink_dimmed else 1.0)
        if self._blink_remaining_ms <= 0:
            self._blink_timer.stop()
            self.setWindowOpacity(1.0)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = round(self.size_px * self._pulse_animation.currentValue())
        inset = (self.width() - size) // 2
        rect = QRect(inset, inset, size, size)

        if not self.pixmap.isNull():
            painter.drawPixmap(rect, self.pixmap)
        else:
            painter.setBrush(QColor("#d4af37"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(rect)
        painter.end()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1a1a1a;
                color: #d4af37;
                border: 1px solid #d4af37;
            }
            QMenu::item:selected {
                background-color: #333333;
            }
        """)
        show_action = menu.addAction("显示程序")
        exit_action = menu.addAction("退出程序")
        
        action = menu.exec(event.globalPos())
        if action == show_action:
            self.showRequested.emit()
        elif action == exit_action:
            if self.parent() and hasattr(self.parent(), "_on_real_quit"):
                self.parent()._on_real_quit()
            else:
                from PyQt6.QtWidgets import QApplication
                QApplication.quit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = True
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._is_dragging and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._is_dragging = False
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.doubleClicked.emit()
        super().mouseDoubleClickEvent(event)
