import os
from PyQt6.QtGui import QColor

class ThemeManager:
    INDUSTRIAL_METAL = "工业金属"
    STARLIGHT = "深海星空"

    # 定义五个具有极端风格差异的主题
    THEMES = {
        "标准经典": {
            "name": "Standard Dark",
            "base": "#2c3e50",
            "accent": "#f1c40f",
            "text": "#ffffff",
            "secondary": "#34495e",
            "card": "#3e5871",
            "button_radius": "6px",
            "border": "1px solid rgba(255, 255, 255, 0.2)",
            "shadow": "0px 5px 15px rgba(0, 0, 0, 0.5)",
            "texture": "resources/standard_grid.png",
            "scrollbar_colors": ("#131d25", "#405364", "#5a7185"),
            "extra_qss": ""
        },
        "北欧极简": {
            "name": "Nordic Charcoal",
            "base": "#f0f4f8", 
            "accent": "#5e81ac",
            "text": "#2e3440",
            "secondary": "#e5e9f0",
            "card": "#5e81ac",
            "button_radius": "4px",
            "border": "1px solid #d8dee9",
            "shadow": "0px 2px 10px rgba(0, 0, 0, 0.05)",
            "texture": "resources/nordic_grid.png",
            "window_background": "resources/nordic_aurora.png",
            "extra_qss": """
                QWidget#central_widget QScrollBar:vertical {
                    background: rgba(13, 26, 47, 185);
                    width: 8px;
                    margin: 0;
                    border-radius: 4px;
                }
                QWidget#central_widget QScrollBar::handle:vertical {
                    background: #435c79;
                    min-height: 24px;
                    border-radius: 4px;
                }
                QWidget#central_widget QScrollBar::handle:vertical:hover { background: #5a7696; }
                QWidget#central_widget QScrollBar::handle:vertical:pressed { background: #6b88a8; }
                QWidget#central_widget QScrollBar::add-line:vertical,
                QWidget#central_widget QScrollBar::sub-line:vertical { height: 0; }
                QWidget#central_widget QScrollBar::add-page:vertical,
                QWidget#central_widget QScrollBar::sub-page:vertical { background: transparent; }
            """
        },
        INDUSTRIAL_METAL: {
            "name": "Industrial Metal",
            "base": "#343a40",
            "accent": "#f8f9fa",
            "text": "#dee2e6",
            "secondary": "#212529",
            "card": "#6c757d",
            "button_radius": "2px",
            "border": "1px solid #ced4da",
            "shadow": "2px 2px 5px rgba(0, 0, 0, 0.8)",
            "texture": "resources/brushed_metal.png",
            "window_background": "resources/metal_chassis.png",
            "extra_qss": ""
        },
        "深海毛玻璃": {
            "name": "Glassmorphic Midnight",
            "base": "#0a192f",
            "accent": "#64ffda",
            "text": "#ffffff",
            "secondary": "rgba(10, 25, 47, 0.6)",
            "card": "#168d91",
            "button_radius": "10px",
            "border": "1px solid rgba(100, 255, 218, 0.25)",
            "shadow": "0px 8px 32px rgba(0, 0, 0, 0.3)",
            "texture": "resources/deep_sea.png",
            "scrollbar_colors": ("rgba(9, 27, 48, 190)", "#2b606e", "#3d8190"),
            "extra_qss": (
                "QMainWindow, QDialog, QWidget#central_widget { background-attachment: fixed; } "
                "QLabel { font-weight: bold; color: #ffffff; } "
                "QComboBox { background-color: rgba(10, 25, 47, 0.65); border: 1px solid rgba(100, 255, 218, 0.3); font-weight: bold; color: #ffffff; } "
                "QComboBox QAbstractItemView { background-color: #0a192f; color: #ffffff; selection-background-color: rgba(100, 255, 218, 0.3); } "
                "QLineEdit { background-color: rgba(10, 25, 47, 0.65); border: 1px solid rgba(100, 255, 218, 0.3); color: #ffffff; }"
            )
        },
        STARLIGHT: {
            "name": "Deep Sea Starlight",
            "base": "#061638",
            "accent": "#19d9ff",
            "text": "#f4f8ff",
            "secondary": "rgba(5, 28, 70, 0.94)",
            "card": "#0877d8",
            "button_radius": "12px",
            "border": "1px solid #168edb",
            "shadow": "0px 6px 18px rgba(0, 196, 255, 0.32)",
            "texture": "resources/deep_sea_starlight.png",
            "window_background": "resources/starlight_ocean.png",
            "extra_qss": (
                "QComboBox { background: rgba(3, 31, 76, 0.96); border: 1px solid #168edb; font-weight: 700; } "
                "QLabel { color: #f4f8ff; font-weight: 600; }"
                """
                QWidget#central_widget QScrollBar:vertical {
                    background: rgba(5, 22, 49, 175); width: 8px; margin: 0; border-radius: 4px;
                }
                QWidget#central_widget QScrollBar::handle:vertical {
                    background: #29577f; min-height: 24px; border-radius: 4px;
                }
                QWidget#central_widget QScrollBar::handle:vertical:hover { background: #387ba7; }
                QWidget#central_widget QScrollBar::add-line:vertical,
                QWidget#central_widget QScrollBar::sub-line:vertical { height: 0; }
                QWidget#central_widget QScrollBar::add-page:vertical,
                QWidget#central_widget QScrollBar::sub-page:vertical { background: transparent; }
                """
            )
        }
    }

    CARD_EDITOR_QSS = """
        QDialog#card_editor_dialog {
            background-color: #061638;
            color: #f4f8ff;
            border: 1px solid #168edb;
        }
        QDialog#card_editor_dialog QLabel {
            color: #f4f8ff;
            min-width: 48px;
        }
        QDialog#card_editor_dialog QLineEdit,
        QDialog#card_editor_dialog QComboBox,
        QDialog#card_editor_dialog QListWidget {
            background-color: #071b3c;
            color: #f4f8ff;
            border: 1px solid #168edb;
            border-radius: 10px;
            padding: 3px 8px;
        }
        QDialog#card_editor_dialog QListWidget::item {
            color: #f4f8ff;
            padding: 3px 4px;
            border-radius: 4px;
        }
        QDialog#card_editor_dialog QListWidget::item:selected {
            background-color: rgba(18, 103, 183, 190);
            color: #ffffff;
        }
        QDialog#card_editor_dialog QListWidget::item:hover:!selected {
            background-color: rgba(25, 217, 255, 36);
        }
        QDialog#card_editor_dialog QListWidget QScrollBar:horizontal,
        QDialog#card_editor_dialog QListWidget QScrollBar:vertical {
            background: #07162e;
            border: none;
            margin: 1px;
        }
        QDialog#card_editor_dialog QListWidget QScrollBar::handle:horizontal,
        QDialog#card_editor_dialog QListWidget QScrollBar::handle:vertical {
            background: #315a7e;
            border-radius: 4px;
            min-width: 18px;
            min-height: 18px;
        }
        QDialog#card_editor_dialog QListWidget QScrollBar::add-line,
        QDialog#card_editor_dialog QListWidget QScrollBar::sub-line {
            width: 0;
            height: 0;
        }
        QDialog#card_editor_dialog QLineEdit:focus,
        QDialog#card_editor_dialog QComboBox:focus {
            border: 1px solid #19d9ff;
        }
        QDialog#card_editor_dialog QComboBox QAbstractItemView {
            background-color: #071b3c;
            color: #f4f8ff;
            selection-background-color: #1267b7;
        }
        QDialog#card_editor_dialog QPushButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #263d58, stop:0.48 #0b1d36, stop:0.82 #07162e, stop:1 #126b86);
            color: #f4f8ff;
            border: 1px solid #8bb9d4;
            border-radius: 16px;
            padding: 4px 10px;
            font-weight: 600;
        }
        QDialog#card_editor_dialog QPushButton:hover {
            border: 1px solid #19d9ff;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #345777, stop:0.48 #10284a, stop:0.82 #09203e, stop:1 #1685a3);
        }
        QDialog#card_editor_dialog QPushButton:pressed {
            background: #07162e;
        }
        QDialog#card_editor_dialog QPushButton:disabled {
            color: #91a8bc;
            border-color: #405b76;
        }
    """

    @classmethod
    def get_card_editor_style_sheet(cls):
        return cls.CARD_EDITOR_QSS

    @classmethod
    def get_style_sheet(cls, theme_name):
        theme = cls.THEMES.get(theme_name, cls.THEMES["标准经典"])
        text_color = theme['text']
        base_bg = theme['base']
        accent = QColor(theme['accent'])
        tint = f"{accent.red()}, {accent.green()}, {accent.blue()}"
        light_theme = QColor(base_bg).lightness() > 128
        rim = "rgba(71, 102, 137, 0.48)" if light_theme else "rgba(235, 249, 255, 0.52)"
        shade = "74, 105, 147" if light_theme else "0, 8, 22"
        
        # 计算纹理的绝对路径并适配 QSS
        # 改用 themes.py 所在目录作为基准，避免工作目录变化导致路径失效
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        texture_path = os.path.join(base_dir, theme['texture']).replace('\\', '/')
        background_qss = ""
        window_background = theme.get("window_background")
        if window_background:
            background_path = os.path.join(base_dir, window_background).replace('\\', '/')
            background_qss = f"""
                QWidget#central_widget {{
                    background-image: none;
                    border-image: url("{background_path}") 0 0 0 0 stretch stretch;
                }}
            """
        industrial_qss = ""
        if theme_name == cls.INDUSTRIAL_METAL:
            industrial_qss = f"""
                QWidget#central_widget QScrollBar:vertical {{
                    background: #181a1d; width: 7px; margin: 0;
                }}
                QWidget#central_widget QScrollBar::handle:vertical {{
                    background: #515a62; min-height: 20px; border-radius: 3px;
                }}
                QWidget#central_widget QScrollBar::add-line:vertical,
                QWidget#central_widget QScrollBar::sub-line:vertical {{ height: 0; }}
                QWidget#central_widget QScrollBar::add-page:vertical,
                QWidget#central_widget QScrollBar::sub-page:vertical {{ background: transparent; }}
            """
        scrollbar_qss = ""
        if scrollbar_colors := theme.get("scrollbar_colors"):
            track, handle, hover = scrollbar_colors
            scrollbar_qss = f"""
                QWidget#central_widget QScrollBar:vertical {{
                    background: {track}; width: 8px; margin: 0; border-radius: 4px;
                }}
                QWidget#central_widget QScrollBar::handle:vertical {{
                    background: {handle}; min-height: 24px; border-radius: 4px;
                }}
                QWidget#central_widget QScrollBar::handle:vertical:hover,
                QWidget#central_widget QScrollBar::handle:vertical:pressed {{ background: {hover}; }}
                QWidget#central_widget QScrollBar::add-line:vertical,
                QWidget#central_widget QScrollBar::sub-line:vertical {{ height: 0; }}
                QWidget#central_widget QScrollBar::add-page:vertical,
                QWidget#central_widget QScrollBar::sub-page:vertical {{ background: transparent; }}
            """

        return f"""
            QMainWindow, QWidget#central_widget {{
                background-color: {base_bg};
                background-image: url("{texture_path}");
                background-repeat: repeat;
                background-position: center;
                color: {text_color};
            }}
            QWidget#container {{
                background-color: transparent; /* 让主窗口纹理透出来 */
            }}
            QDialog#card_editor_dialog {{
                background-color: {base_bg};
                color: {text_color};
                border: 1px solid {rim};
            }}
            QDialog#card_editor_dialog QLabel {{
                color: {text_color};
                min-width: 48px;
            }}
            QDialog#card_editor_dialog QPushButton {{
                min-width: 0;
            }}
            QLabel {{
                color: {text_color};
            }}
            QPushButton {{
                background: qlineargradient(x1:0.18, y1:0, x2:0.48, y2:1,
                    stop:0 rgba(255, 255, 255, 0.57), stop:0.12 rgba(255, 255, 255, 0.27),
                    stop:0.47 rgba({tint}, 0.14), stop:0.51 rgba({shade}, 0.18),
                    stop:0.84 rgba({shade}, 0.31), stop:1 rgba({tint}, 0.33));
                color: {text_color};
                border: 1px solid {rim};
                padding: 5px 12px;
                border-radius: 12px;
                font-weight: 600;
                min-height: 18px;
            }}
            QPushButton:hover, QPushButton:checked {{
                background: qlineargradient(x1:0.18, y1:0, x2:0.48, y2:1,
                    stop:0 rgba(255, 255, 255, 0.67), stop:0.15 rgba(255, 255, 255, 0.35),
                    stop:0.48 rgba({tint}, 0.27), stop:0.52 rgba({shade}, 0.20),
                    stop:0.84 rgba({tint}, 0.17), stop:1 rgba({tint}, 0.48));
            }}
            QPushButton:hover, QPushButton:focus, QPushButton:checked {{
                border: 1px solid {theme['accent']};
            }}
            QPushButton:pressed {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba({shade}, 0.42), stop:0.76 rgba({tint}, 0.26),
                    stop:1 rgba(255, 255, 255, 0.31));
                padding-top: 6px;
                padding-bottom: 4px;
            }}
            QPushButton:disabled {{
                color: {"#64748b" if light_theme else "#a6b4c8"};
                background-color: {theme['secondary']};
                border: 1px solid {rim};
            }}
            QComboBox {{
                background-color: {theme['secondary']};
                color: {text_color};
                border: {theme['border']};
                border-radius: {theme['button_radius']};
                padding: 3px 8px;
                min-height: 22px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {theme['secondary']};
                color: {text_color};
                selection-background-color: {theme['accent']};
                selection-color: {base_bg};
            }}
            QLineEdit {{
                background-color: {theme['secondary']};
                color: {text_color};
                border: {theme['border']};
                border-radius: {theme['button_radius']};
                padding: 4px 7px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid {theme['accent']};
            }}
            QMenu {{
                background-color: {theme['secondary']};
                color: {text_color};
                border: {theme['border']};
                padding: 4px;
            }}
            QMenu::item {{
                padding: 5px 18px;
                border-radius: 3px;
            }}
            QMenu::item:selected {{
                background-color: {theme['accent']};
                color: {base_bg};
            }}
            QScrollArea {{
                border: none;
                background-color: transparent;
            }}
            
            {theme['extra_qss']}
            {background_qss}
            {industrial_qss}
            {scrollbar_qss}

            QMessageBox {{
                background: #142238;
                color: #eaf1ff;
                border: 1px solid #334d6d;
                border-radius: 8px;
            }}
            QMessageBox QLabel {{
                background: transparent;
                color: #eaf1ff;
                font-weight: normal;
                min-width: 310px;
                padding: 8px 4px;
            }}
            QMessageBox QPushButton {{
                background: #304968;
                color: #f2f6ff;
                border: 1px solid transparent;
                border-radius: 6px;
                min-width: 64px;
                min-height: 18px;
                padding: 4px 12px;
                font-weight: 500;
            }}
            QMessageBox QPushButton:hover {{
                background: #3c587a;
            }}
            QMessageBox QPushButton:focus {{
                border: 1px solid #a6c6ef;
            }}
            QMessageBox QPushButton:pressed {{
                background: #263c57;
                padding: 4px 12px;
            }}
            QMessageBox QPushButton:disabled {{
                background: #24344a;
                color: #a9b7ca;
            }}
        """

    @classmethod
    def get_theme_config(cls, theme_name):
        return cls.THEMES.get(theme_name, cls.THEMES["标准经典"])
