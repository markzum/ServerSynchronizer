"""
Modern High-Tech styles for Server Synchronizer.
"""

# Color palette
COLORS = {
    # Base colors
    'bg_dark': '#0D1117',
    'bg_medium': '#161B22',
    'bg_light': '#21262D',
    'bg_card': '#1C2128',
    
    # Accents
    'accent_primary': '#58A6FF',
    'accent_secondary': '#79C0FF',
    'accent_success': '#3FB950',
    'accent_warning': '#D29922',
    'accent_danger': '#F85149',
    'accent_purple': '#A371F7',
    'accent_cyan': '#39D353',
    
    # Text
    'text_primary': '#E6EDF3',
    'text_secondary': '#8B949E',
    'text_muted': '#6E7681',
    
    # Borders
    'border': '#30363D',
    'border_light': '#3D444D',
    
    # Glassmorphism
    'glass_bg': 'rgba(22, 27, 34, 0.85)',
    'glass_border': 'rgba(88, 166, 255, 0.2)',
}

# Main application style
MAIN_STYLE = f"""
/* ========== MAIN STYLES ========== */
QMainWindow, QDialog {{
    background-color: {COLORS['bg_dark']};
}}

QWidget {{
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', 'SF Pro Display', system-ui;
}}

/* ========== КНОПКИ ========== */
QPushButton {{
    background-color: {COLORS['bg_light']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {COLORS['border_light']};
    border-color: {COLORS['accent_primary']};
}}

QPushButton:pressed {{
    background-color: {COLORS['bg_medium']};
}}

QPushButton:disabled {{
    background-color: {COLORS['bg_medium']};
    color: {COLORS['text_muted']};
    border-color: {COLORS['border']};
}}

/* Основная кнопка действия */
QPushButton#primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {COLORS['accent_primary']}, stop:1 {COLORS['accent_purple']});
    color: white;
    border: none;
    font-weight: 600;
}}

QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {COLORS['accent_secondary']}, stop:1 {COLORS['accent_primary']});
}}

QPushButton#primary:disabled {{
    background: {COLORS['bg_light']};
    color: {COLORS['text_muted']};
}}

/* Кнопка опасного действия */
QPushButton#danger {{
    background-color: rgba(248, 81, 73, 0.15);
    color: {COLORS['accent_danger']};
    border-color: rgba(248, 81, 73, 0.4);
}}

QPushButton#danger:hover {{
    background-color: rgba(248, 81, 73, 0.25);
    border-color: {COLORS['accent_danger']};
}}

/* Кнопка успеха */
QPushButton#success {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {COLORS['accent_success']}, stop:1 {COLORS['accent_cyan']});
    color: white;
    border: none;
    font-weight: 600;
}}

QPushButton#success:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #4ADB5C, stop:1 #45E35F);
}}

/* ========== ПОЛЯ ВВОДА ========== */
QLineEdit, QSpinBox, QComboBox {{
    background-color: {COLORS['bg_medium']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px 14px;
    color: {COLORS['text_primary']};
    font-size: 13px;
    selection-background-color: {COLORS['accent_primary']};
}}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border-color: {COLORS['accent_primary']};
    background-color: {COLORS['bg_light']};
}}

QLineEdit:hover, QSpinBox:hover, QComboBox:hover {{
    border-color: {COLORS['border_light']};
}}

QLineEdit::placeholder {{
    color: {COLORS['text_muted']};
}}

QTextEdit {{
    background-color: {COLORS['bg_medium']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px;
    color: {COLORS['text_primary']};
    font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
    font-size: 12px;
    selection-background-color: {COLORS['accent_primary']};
}}

QTextEdit:focus {{
    border-color: {COLORS['accent_primary']};
}}

/* ========== КОМБОБОКС ========== */
QComboBox::drop-down {{
    border: none;
    padding-right: 12px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {COLORS['text_secondary']};
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS['bg_medium']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {COLORS['accent_primary']};
}}

/* ========== СПИСКИ И ДЕРЕВЬЯ ========== */
QListWidget, QTreeWidget {{
    background-color: {COLORS['bg_medium']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 4px 4px 4px 8px;
    outline: none;
    selection-background-color: transparent;
}}

QListWidget::item, QTreeWidget::item {{
    padding: 12px 16px 12px 8px;
    border-radius: 8px;
    margin: 2px 4px 2px 0px;
    background: transparent;
}}

QListWidget::item:selected, QTreeWidget::item:selected {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(88, 166, 255, 0.2), stop:1 rgba(163, 113, 247, 0.2));
    border: 1px solid rgba(88, 166, 255, 0.3);
}}

/* Убираем синий индикатор выделения веток */
QTreeWidget::branch {{
    background: transparent;
}}

QTreeWidget::branch:selected {{
    background: transparent;
}}

QTreeWidget::branch:hover {{
    background: transparent;
}}

QTreeWidget::branch:has-siblings:!adjoins-item {{
    background: transparent;
}}

QTreeWidget::branch:has-siblings:adjoins-item {{
    background: transparent;
}}

QTreeWidget::branch:!has-children:!has-siblings:adjoins-item {{
    background: transparent;
}}

QTreeWidget::branch:has-children:!has-siblings:closed,
QTreeWidget::branch:closed:has-children:has-siblings {{
    background: transparent;
    border-image: none;
    image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMiIgaGVpZ2h0PSIxMiIgdmlld0JveD0iMCAwIDEyIDEyIj48cGF0aCBmaWxsPSIjOEI5NDlFIiBkPSJNNCAyTDEwIDZMNCA5VjJaIi8+PC9zdmc+);
}}

QTreeWidget::branch:open:has-children:!has-siblings,
QTreeWidget::branch:open:has-children:has-siblings {{
    background: transparent;
    border-image: none;
    image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMiIgaGVpZ2h0PSIxMiIgdmlld0JveD0iMCAwIDEyIDEyIj48cGF0aCBmaWxsPSIjOEI5NDlFIiBkPSJNMiA0TDYgMTBMOSA0SDJaIi8+PC9zdmc+);
}}

QListWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
    background-color: {COLORS['bg_light']};
}}

/* ========== ПРОГРЕСС-БАР ========== */
QProgressBar {{
    background-color: {COLORS['bg_medium']};
    border: none;
    border-radius: 10px;
    text-align: center;
    color: {COLORS['text_primary']};
    font-weight: 600;
    font-size: 12px;
}}

QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['accent_primary']}, stop:0.5 {COLORS['accent_purple']}, stop:1 {COLORS['accent_cyan']});
    border-radius: 10px;
}}

/* ========== ГРУППЫ ========== */
QGroupBox {{
    background-color: {COLORS['bg_card']};
    border: 1px solid {COLORS['border']};
    border-radius: 16px;
    margin-top: 20px;
    padding: 20px 16px 16px 16px;
    font-weight: 600;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 20px;
    top: 8px;
    padding: 0 12px;
    color: {COLORS['accent_primary']};
    font-size: 14px;
}}

/* ========== ТАБЫ ========== */
QTabWidget::pane {{
    background-color: {COLORS['bg_card']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 16px;
}}

QTabBar::tab {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    padding: 12px 24px;
    margin-right: 4px;
    border: none;
    border-bottom: 2px solid transparent;
    font-weight: 500;
}}

QTabBar::tab:selected {{
    color: {COLORS['accent_primary']};
    border-bottom-color: {COLORS['accent_primary']};
}}

QTabBar::tab:hover:!selected {{
    color: {COLORS['text_primary']};
    background-color: {COLORS['bg_light']};
    border-radius: 8px 8px 0 0;
}}

/* ========== СКРОЛЛБАР ========== */
QScrollBar:vertical {{
    background-color: transparent;
    width: 10px;
    margin: 4px;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['border']};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['border_light']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 10px;
    margin: 4px;
}}

QScrollBar::handle:horizontal {{
    background-color: {COLORS['border']};
    border-radius: 5px;
    min-width: 30px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {COLORS['border_light']};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ========== ЛЕЙБЛЫ ========== */
QLabel {{
    color: {COLORS['text_primary']};
    background: transparent;
}}

QLabel#title {{
    font-size: 24px;
    font-weight: 700;
    color: {COLORS['text_primary']};
}}

QLabel#subtitle {{
    font-size: 13px;
    color: {COLORS['text_secondary']};
}}

QLabel#status {{
    font-size: 12px;
    color: {COLORS['text_secondary']};
    padding: 4px 0;
}}

/* ========== TOOLTIP ========== */
QToolTip {{
    background-color: {COLORS['bg_light']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
}}

/* ========== MESSAGE BOX ========== */
QMessageBox {{
    background-color: {COLORS['bg_medium']};
}}

QMessageBox QLabel {{
    color: {COLORS['text_primary']};
}}
"""

# Стиль для карточки проекта
PROJECT_CARD_STYLE = f"""
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {COLORS['bg_card']}, stop:1 {COLORS['bg_light']});
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 16px;
"""

# Стиль для стеклянных панелей (glassmorphism)
GLASS_PANEL_STYLE = f"""
    background-color: {COLORS['glass_bg']};
    border: 1px solid {COLORS['glass_border']};
    border-radius: 16px;
"""

