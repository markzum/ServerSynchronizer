"""
Master password input dialog for unlocking encryption.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, 
    QPushButton, QLabel, QFrame, QCheckBox, QMessageBox
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QFont

import qtawesome as qta

from styles import MAIN_STYLE, COLORS
from crypto import password_manager


class MasterPasswordDialog(QDialog):
    """Диалог ввода мастер-пароля."""
    
    def __init__(self, is_first_run: bool = False, parent=None):
        super().__init__(parent)
        self.is_first_run = is_first_run
        self.setup_ui()
        self.start_animation()
    
    def setup_ui(self):
        self.setWindowTitle("🔐 Master Password")
        self.setFixedSize(450, 380 if self.is_first_run else 320)
        self.setModal(True)
        
        # Remove close button
        self.setWindowFlags(
            Qt.WindowType.Dialog | 
            Qt.WindowType.CustomizeWindowHint | 
            Qt.WindowType.WindowTitleHint
        )
        
        self.setStyleSheet(MAIN_STYLE)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)
        
        # Icon and title
        header = QVBoxLayout()
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setSpacing(12)
        
        icon_label = QLabel()
        icon_label.setPixmap(qta.icon('fa5s.shield-alt', color=COLORS['accent_primary']).pixmap(QSize(56, 56)))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(icon_label)
        
        if self.is_first_run:
            title = QLabel("Create Master Password")
            subtitle = QLabel("This password will encrypt all your server credentials.\nMake sure to remember it!")
        else:
            title = QLabel("Enter Master Password")
            subtitle = QLabel("Unlock your encrypted credentials")
        
        title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color: {COLORS['text_primary']};")
        header.addWidget(title)
        
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        subtitle.setWordWrap(True)
        header.addWidget(subtitle)
        
        layout.addLayout(header)
        
        # Password field
        password_frame = QFrame()
        password_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_medium']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        password_layout = QVBoxLayout(password_frame)
        password_layout.setContentsMargins(16, 16, 16, 16)
        password_layout.setSpacing(12)
        
        # Password input field
        input_layout = QHBoxLayout()
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter master password...")
        self.password_input.setMinimumHeight(44)
        self.password_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['bg_light']};
                border: none;
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
                color: {COLORS['text_primary']};
            }}
        """)
        self.password_input.returnPressed.connect(self.try_unlock)
        input_layout.addWidget(self.password_input)
        
        # Show/hide password button
        self.toggle_btn = QPushButton()
        self.toggle_btn.setIcon(qta.icon('fa5s.eye', color=COLORS['text_secondary']))
        self.toggle_btn.setFixedSize(44, 44)
        self.toggle_btn.setCheckable(True)
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_light']};
                border: none;
                border-radius: 8px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['border']};
            }}
        """)
        self.toggle_btn.toggled.connect(self.toggle_password_visibility)
        input_layout.addWidget(self.toggle_btn)
        
        password_layout.addLayout(input_layout)
        
        # Password confirmation (first run only)
        if self.is_first_run:
            self.confirm_input = QLineEdit()
            self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.confirm_input.setPlaceholderText("Confirm master password...")
            self.confirm_input.setMinimumHeight(44)
            self.confirm_input.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {COLORS['bg_light']};
                    border: none;
                    border-radius: 8px;
                    padding: 10px 14px;
                    font-size: 14px;
                    color: {COLORS['text_primary']};
                }}
            """)
            self.confirm_input.returnPressed.connect(self.try_unlock)
            password_layout.addWidget(self.confirm_input)
        
        layout.addWidget(password_frame)
        
        # Error status
        self.error_label = QLabel()
        self.error_label.setStyleSheet(f"color: {COLORS['accent_danger']}; font-size: 12px;")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.hide()
        layout.addWidget(self.error_label)
        
        # Buttons
        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        
        # Exit button (only if not first run)
        if not self.is_first_run:
            exit_btn = QPushButton("  Exit")
            exit_btn.setIcon(qta.icon('fa5s.sign-out-alt', color=COLORS['text_secondary']))
            exit_btn.setMinimumHeight(44)
            exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            exit_btn.clicked.connect(self.reject)
            buttons.addWidget(exit_btn)
        
        buttons.addStretch()
        
        unlock_btn = QPushButton("  " + ("Create" if self.is_first_run else "Unlock"))
        unlock_btn.setObjectName("success")
        unlock_btn.setIcon(qta.icon('fa5s.unlock-alt' if not self.is_first_run else 'fa5s.check', color='white'))
        unlock_btn.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        unlock_btn.setMinimumHeight(44)
        unlock_btn.setMinimumWidth(120)
        unlock_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        unlock_btn.clicked.connect(self.try_unlock)
        buttons.addWidget(unlock_btn)
        
        layout.addLayout(buttons)
        
        # Security info
        info_frame = QFrame()
        info_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(88, 166, 255, 0.1);
                border: 1px solid rgba(88, 166, 255, 0.2);
                border-radius: 8px;
            }}
        """)
        info_layout = QHBoxLayout(info_frame)
        info_layout.setContentsMargins(12, 8, 12, 8)
        
        info_icon = QLabel()
        info_icon.setPixmap(qta.icon('fa5s.info-circle', color=COLORS['accent_primary']).pixmap(QSize(14, 14)))
        info_layout.addWidget(info_icon)
        
        info_text = QLabel("Passwords are encrypted with AES-256")
        info_text.setStyleSheet(f"color: {COLORS['accent_primary']}; font-size: 11px;")
        info_layout.addWidget(info_text)
        info_layout.addStretch()
        
        layout.addWidget(info_frame)
    
    def start_animation(self):
        """Анимация появления."""
        self.setWindowOpacity(0.0)
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(200)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.start()
    
    def toggle_password_visibility(self, checked: bool):
        """Переключить видимость пароля."""
        if checked:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_btn.setIcon(qta.icon('fa5s.eye-slash', color=COLORS['accent_primary']))
            if self.is_first_run:
                self.confirm_input.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_btn.setIcon(qta.icon('fa5s.eye', color=COLORS['text_secondary']))
            if self.is_first_run:
                self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
    
    def try_unlock(self):
        """Попытаться разблокировать с введённым паролем."""
        password = self.password_input.text()
        
        if not password:
            self.show_error("Please enter a password")
            return
        
        if len(password) < 4:
            self.show_error("Password must be at least 4 characters")
            return
        
        if self.is_first_run:
            confirm = self.confirm_input.text()
            if password != confirm:
                self.show_error("Passwords do not match")
                return
        
        # Try to unlock
        if password_manager.set_master_password(password):
            self.accept()
        else:
            self.show_error("Incorrect password")
            self.password_input.clear()
            self.password_input.setFocus()
    
    def show_error(self, message: str):
        """Показать сообщение об ошибке."""
        self.error_label.setText(f"⚠️ {message}")
        self.error_label.show()


def check_first_run() -> bool:
    """Check if this is first run (no .test file)."""
    from pathlib import Path
    return not Path("Projects/.test").exists()


def show_master_password_dialog(parent=None) -> bool:
    """
    Show master password dialog.
    Returns True if successfully unlocked.
    """
    is_first = check_first_run()
    dialog = MasterPasswordDialog(is_first_run=is_first, parent=parent)
    result = dialog.exec()
    return result == QDialog.DialogCode.Accepted

