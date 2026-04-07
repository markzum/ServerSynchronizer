"""
Dialogs for editing and managing projects - Modern High-Tech UI.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QSpinBox, QTextEdit, QPushButton,
    QFileDialog, QListWidget, QListWidgetItem, QLabel,
    QGroupBox, QMessageBox, QTabWidget, QWidget,
    QComboBox, QInputDialog, QFrame, QGraphicsOpacityEffect,
    QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QFont

import qtawesome as qta

from project_manager import ProjectManager, Project, ServerConfig
from styles import MAIN_STYLE, COLORS


class ModernLineEdit(QLineEdit):
    """Modern input field with icon."""
    
    def __init__(self, icon_name: str = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if icon_name:
            # Add padding for icon
            pass


class ProjectEditorDialog(QDialog):
    """Диалог редактирования проекта."""
    
    def __init__(self, project: Project = None, project_manager: ProjectManager = None, parent=None):
        super().__init__(parent)
        self.project = project or Project()
        self.project_manager = project_manager
        self.is_new = project is None
        self.setup_ui()
        self.load_data()
        self.start_animation()
    
    def setup_ui(self):
        """Настройка интерфейса."""
        title = "New Project" if self.is_new else f"Edit: {self.project.name}"
        self.setWindowTitle(title)
        self.setMinimumSize(600, 680)
        self.resize(650, 750)
        
        # Apply styles
        self.setStyleSheet(MAIN_STYLE)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Header
        header = QHBoxLayout()
        
        icon_label = QLabel()
        icon_label.setPixmap(qta.icon(
            'fa5s.edit' if not self.is_new else 'fa5s.plus-circle',
            color=COLORS['accent_primary']
        ).pixmap(QSize(28, 28)))
        header.addWidget(icon_label)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {COLORS['text_primary']};")
        header.addWidget(title_label)
        
        header.addStretch()
        layout.addLayout(header)
        
        # Tabs
        tabs = QTabWidget()
        tabs.setFont(QFont("Segoe UI", 11))
        
        # ========== GENERAL ==========
        basic_scroll = QScrollArea()
        basic_scroll.setWidgetResizable(True)
        basic_scroll.setFrameShape(QFrame.Shape.NoFrame)
        basic_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollArea > QWidget > QWidget {{
                background-color: transparent;
            }}
        """)
        
        basic_tab = QWidget()
        basic_layout = QVBoxLayout(basic_tab)
        basic_layout.setSpacing(16)
        basic_layout.setContentsMargins(8, 16, 16, 8)
        
        # Name
        name_group = self.create_input_group(
            "Project Name",
            "fa5s.tag",
            "Enter project name..."
        )
        self.name_edit = name_group.findChild(QLineEdit)
        basic_layout.addWidget(name_group)
        
        # Group
        group_frame = QFrame()
        group_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_medium']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 4px;
            }}
        """)
        group_inner = QVBoxLayout(group_frame)
        group_inner.setContentsMargins(16, 12, 16, 12)
        group_inner.setSpacing(8)
        
        group_header = QHBoxLayout()
        group_icon = QLabel()
        group_icon.setPixmap(qta.icon('fa5s.folder', color=COLORS['accent_warning']).pixmap(QSize(16, 16)))
        group_header.addWidget(group_icon)
        group_label = QLabel("Group")
        group_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: 500;")
        group_header.addWidget(group_label)
        group_header.addStretch()
        group_inner.addLayout(group_header)
        
        self.group_combo = QComboBox()
        self.group_combo.setEditable(True)
        self.group_combo.setPlaceholderText("No group")
        self.group_combo.setMinimumHeight(40)
        if self.project_manager:
            self.group_combo.addItems(self.project_manager.get_groups())
        group_inner.addWidget(self.group_combo)
        
        basic_layout.addWidget(group_frame)
        
        # Local folder
        local_group = self.create_input_group(
            "Local Folder",
            "fa5s.folder-open",
            "C:\\Projects\\MyApp",
            has_browse=True
        )
        self.local_folder_edit = local_group.findChild(QLineEdit)
        basic_layout.addWidget(local_group)
        
        # Remote folder
        remote_group = self.create_input_group(
            "Remote Folder",
            "fa5s.server",
            "/var/www/myapp"
        )
        self.remote_folder_edit = remote_group.findChild(QLineEdit)
        basic_layout.addWidget(remote_group)
        
        # Command
        cmd_group = self.create_input_group(
            "Post-Deploy Command",
            "fa5s.terminal",
            "sudo systemctl restart nginx"
        )
        self.command_edit = cmd_group.findChild(QLineEdit)
        basic_layout.addWidget(cmd_group)
        
        basic_layout.addStretch()
        basic_scroll.setWidget(basic_tab)
        tabs.addTab(basic_scroll, qta.icon('fa5s.info-circle', color=COLORS['text_secondary']), "General")
        
        # ========== SERVER ==========
        server_scroll = QScrollArea()
        server_scroll.setWidgetResizable(True)
        server_scroll.setFrameShape(QFrame.Shape.NoFrame)
        server_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollArea > QWidget > QWidget {{
                background-color: transparent;
            }}
        """)
        
        server_tab = QWidget()
        server_layout = QVBoxLayout(server_tab)
        server_layout.setSpacing(16)
        server_layout.setContentsMargins(8, 16, 16, 8)
        
        # Host
        host_group = self.create_input_group(
            "Host",
            "fa5s.globe",
            "example.com or 192.168.1.100"
        )
        self.host_edit = host_group.findChild(QLineEdit)
        server_layout.addWidget(host_group)
        
        # Port
        port_frame = QFrame()
        port_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_medium']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 4px;
            }}
        """)
        port_inner = QVBoxLayout(port_frame)
        port_inner.setContentsMargins(16, 12, 16, 12)
        port_inner.setSpacing(8)
        
        port_header = QHBoxLayout()
        port_icon = QLabel()
        port_icon.setPixmap(qta.icon('fa5s.plug', color=COLORS['accent_cyan']).pixmap(QSize(16, 16)))
        port_header.addWidget(port_icon)
        port_label = QLabel("Port")
        port_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: 500;")
        port_header.addWidget(port_label)
        port_header.addStretch()
        port_inner.addLayout(port_header)
        
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(22)
        self.port_spin.setMinimumHeight(40)
        port_inner.addWidget(self.port_spin)
        
        server_layout.addWidget(port_frame)
        
        # Username
        user_group = self.create_input_group(
            "Username",
            "fa5s.user",
            "root"
        )
        self.username_edit = user_group.findChild(QLineEdit)
        server_layout.addWidget(user_group)

        # Authentication method
        auth_frame = QFrame()
        auth_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_medium']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 4px;
            }}
        """)
        auth_inner = QVBoxLayout(auth_frame)
        auth_inner.setContentsMargins(16, 12, 16, 12)
        auth_inner.setSpacing(8)

        auth_header = QHBoxLayout()
        auth_icon = QLabel()
        auth_icon.setPixmap(qta.icon('fa5s.user-shield', color=COLORS['accent_warning']).pixmap(QSize(16, 16)))
        auth_header.addWidget(auth_icon)
        auth_label = QLabel("Authentication")
        auth_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: 500;")
        auth_header.addWidget(auth_label)
        auth_header.addStretch()
        auth_inner.addLayout(auth_header)

        self.auth_method_combo = QComboBox()
        self.auth_method_combo.setMinimumHeight(40)
        self.auth_method_combo.addItem("Password", "password")
        self.auth_method_combo.addItem("Private Key", "private_key")
        self.auth_method_combo.currentIndexChanged.connect(self.update_auth_fields_visibility)
        auth_inner.addWidget(self.auth_method_combo)

        server_layout.addWidget(auth_frame)
        
        # Password
        self.pass_group = self.create_input_group(
            "Password",
            "fa5s.key",
            "••••••••",
            is_password=True
        )
        self.password_edit = self.pass_group.findChild(QLineEdit)
        server_layout.addWidget(self.pass_group)

        # Private key path
        self.private_key_group = self.create_input_group(
            "Private Key Path",
            "fa5s.file-signature",
            "C:\\Users\\user\\.ssh\\id_rsa",
            has_browse=True,
            browse_file=True
        )
        self.private_key_edit = self.private_key_group.findChild(QLineEdit)
        server_layout.addWidget(self.private_key_group)
        
        # Encryption info
        security_frame = QFrame()
        security_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(63, 185, 80, 0.1);
                border: 1px solid rgba(63, 185, 80, 0.3);
                border-radius: 10px;
            }}
        """)
        security_layout = QHBoxLayout(security_frame)
        security_layout.setContentsMargins(12, 10, 12, 10)
        
        security_icon = QLabel()
        security_icon.setPixmap(qta.icon('fa5s.shield-alt', color=COLORS['accent_success']).pixmap(QSize(16, 16)))
        security_layout.addWidget(security_icon)
        
        security_text = QLabel("Password is encrypted with AES-256")
        security_text.setStyleSheet(f"color: {COLORS['accent_success']}; font-size: 11px;")
        security_layout.addWidget(security_text)
        security_layout.addStretch()
        
        server_layout.addWidget(security_frame)
        server_layout.addStretch()
        server_scroll.setWidget(server_tab)
        tabs.addTab(server_scroll, qta.icon('fa5s.server', color=COLORS['text_secondary']), "Server")
        
        # ========== ИСКЛЮЧЕНИЯ ==========
        exclude_tab = QWidget()
        exclude_layout = QVBoxLayout(exclude_tab)
        exclude_layout.setSpacing(12)
        exclude_layout.setContentsMargins(8, 16, 8, 8)
        
        exclude_header = QHBoxLayout()
        exclude_icon = QLabel()
        exclude_icon.setPixmap(qta.icon('fa5s.filter', color=COLORS['accent_danger']).pixmap(QSize(18, 18)))
        exclude_header.addWidget(exclude_icon)
        exclude_title = QLabel("Exclude Patterns")
        exclude_title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        exclude_title.setStyleSheet(f"color: {COLORS['text_primary']};")
        exclude_header.addWidget(exclude_title)
        exclude_header.addStretch()
        exclude_layout.addLayout(exclude_header)
        
        self.exclude_edit = QTextEdit()
        self.exclude_edit.setPlaceholderText(
            "Enter patterns to exclude (one per line):\n\n"
            "# Examples:\n"
            "*.log\n"
            "node_modules/\n"
            ".git/\n"
            "__pycache__/\n"
            ".env"
        )
        self.exclude_edit.setFont(QFont("Cascadia Code", 11))
        self.exclude_edit.setMinimumHeight(200)
        exclude_layout.addWidget(self.exclude_edit)
        
        # Hints
        hints_frame = QFrame()
        hints_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(88, 166, 255, 0.1);
                border: 1px solid rgba(88, 166, 255, 0.2);
                border-radius: 10px;
            }}
        """)
        hints_layout = QVBoxLayout(hints_frame)
        hints_layout.setContentsMargins(12, 10, 12, 10)
        
        hints_title = QLabel("Gitignore-style patterns:")
        hints_title.setStyleSheet(f"color: {COLORS['accent_primary']}; font-weight: 600; font-size: 12px;")
        hints_layout.addWidget(hints_title)
        
        hints_text = QLabel("• * — matches any characters\n• ** — matches any directories\n• ! — negate pattern")
        hints_text.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 11px;")
        hints_layout.addWidget(hints_text)
        
        exclude_layout.addWidget(hints_frame)
        
        tabs.addTab(exclude_tab, qta.icon('fa5s.ban', color=COLORS['text_secondary']), "Exclude")
        
        layout.addWidget(tabs)
        
        # Buttons
        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        
        cancel_btn = QPushButton("  Cancel")
        cancel_btn.setIcon(qta.icon('fa5s.times', color=COLORS['text_secondary']))
        cancel_btn.setMinimumHeight(44)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(cancel_btn)
        
        buttons.addStretch()
        
        save_btn = QPushButton("  Save Project")
        save_btn.setObjectName("success")
        save_btn.setIcon(qta.icon('fa5s.check', color='white'))
        save_btn.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        save_btn.setMinimumHeight(44)
        save_btn.setMinimumWidth(140)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self.save_project)
        buttons.addWidget(save_btn)
        
        layout.addLayout(buttons)
    
    def create_input_group(self, label: str, icon: str, placeholder: str,
                          has_browse: bool = False, is_password: bool = False,
                          browse_file: bool = False) -> QFrame:
        """Создать группу ввода с иконкой и лейблом."""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_medium']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 4px;
            }}
            QFrame:focus-within {{
                border-color: {COLORS['accent_primary']};
            }}
        """)
        
        inner_layout = QVBoxLayout(frame)
        inner_layout.setContentsMargins(16, 12, 16, 12)
        inner_layout.setSpacing(8)
        
        # Header with icon
        header = QHBoxLayout()
        
        icon_label = QLabel()
        icon_label.setPixmap(qta.icon(icon, color=COLORS['accent_primary']).pixmap(QSize(16, 16)))
        header.addWidget(icon_label)
        
        text_label = QLabel(label)
        text_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: 500;")
        header.addWidget(text_label)
        
        header.addStretch()
        inner_layout.addLayout(header)
        
        # Input field
        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)
        
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setMinimumHeight(40)
        line_edit.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['bg_light']};
                border: none;
                border-radius: 8px;
                padding: 8px 12px;
                color: {COLORS['text_primary']};
            }}
        """)
        if is_password:
            line_edit.setEchoMode(QLineEdit.EchoMode.Password)
        input_layout.addWidget(line_edit)
        
        if has_browse:
            browse_btn = QPushButton()
            browse_btn.setIcon(qta.icon('fa5s.folder-open', color=COLORS['accent_primary']))
            browse_btn.setIconSize(QSize(16, 16))
            browse_btn.setFixedSize(40, 40)
            browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            browse_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['bg_light']};
                    border: none;
                    border-radius: 8px;
                }}
                QPushButton:hover {{
                    background-color: {COLORS['border']};
                }}
            """)
            if browse_file:
                browse_btn.clicked.connect(lambda: self.browse_file(line_edit))
            else:
                browse_btn.clicked.connect(lambda: self.browse_folder(line_edit))
            input_layout.addWidget(browse_btn)
        
        inner_layout.addLayout(input_layout)
        
        return frame
    
    def browse_folder(self, line_edit: QLineEdit):
        """Выбор папки."""
        folder = QFileDialog.getExistingDirectory(self, "Select Folder", line_edit.text())
        if folder:
            line_edit.setText(folder)

    def browse_file(self, line_edit: QLineEdit):
        """Выбор файла."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Private Key",
            line_edit.text(),
            "Private Key Files (*.pem *.ppk *.key *id_rsa *id_ed25519);;All Files (*)"
        )
        if file_path:
            line_edit.setText(file_path)

    def update_auth_fields_visibility(self, _index: int = -1):
        """Показать только поля для выбранного метода аутентификации."""
        auth_method = self.auth_method_combo.currentData()
        is_password_mode = auth_method == "password"

        self.pass_group.setVisible(is_password_mode)
        self.private_key_group.setVisible(not is_password_mode)
    
    def start_animation(self):
        """Анимация появления."""
        self.setWindowOpacity(0.0)
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(250)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.start()
    
    def load_data(self):
        """Загрузить данные проекта в форму."""
        self.name_edit.setText(self.project.name)
        self.group_combo.setCurrentText(self.project.group)
        self.local_folder_edit.setText(self.project.local_folder)
        self.remote_folder_edit.setText(self.project.remote_folder)
        self.command_edit.setText(self.project.post_sync_command)
        
        self.host_edit.setText(self.project.server.host)
        self.port_spin.setValue(self.project.server.port)
        self.username_edit.setText(self.project.server.username)
        self.password_edit.setText(self.project.server.password)
        self.private_key_edit.setText(self.project.server.private_key_path)

        auth_method = self.project.server.auth_method if self.project.server.auth_method in ("password", "private_key") else "password"
        self.auth_method_combo.setCurrentIndex(0 if auth_method == "password" else 1)
        self.update_auth_fields_visibility()
        
        self.exclude_edit.setPlainText('\n'.join(self.project.exclude_patterns))
    
    def save_project(self):
        """Save project."""
        # Validation
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Error", "Please enter a project name")
            return
        
        if not self.local_folder_edit.text().strip():
            QMessageBox.warning(self, "Error", "Please specify local folder")
            return
        
        if not self.host_edit.text().strip():
            QMessageBox.warning(self, "Error", "Please specify server host")
            return

        auth_method = self.auth_method_combo.currentData()
        if auth_method == "private_key" and not self.private_key_edit.text().strip():
            QMessageBox.warning(self, "Error", "Please specify private key path")
            return
        
        # Update project
        self.project.name = self.name_edit.text().strip()
        self.project.group = self.group_combo.currentText().strip()
        self.project.local_folder = self.local_folder_edit.text().strip()
        self.project.remote_folder = self.remote_folder_edit.text().strip()
        self.project.post_sync_command = self.command_edit.text().strip()
        
        self.project.server = ServerConfig(
            host=self.host_edit.text().strip(),
            port=self.port_spin.value(),
            username=self.username_edit.text().strip(),
            auth_method=auth_method,
            password=self.password_edit.text() if auth_method == "password" else "",
            private_key_path=self.private_key_edit.text().strip() if auth_method == "private_key" else "",
        )
        
        # Parse exclusions
        exclude_text = self.exclude_edit.toPlainText()
        patterns = [
            line.strip() 
            for line in exclude_text.split('\n') 
            if line.strip() and not line.strip().startswith('#')
        ]
        self.project.exclude_patterns = patterns
        
        self.accept()


class ProjectManagerDialog(QDialog):
    """Диалог управления списком проектов."""
    
    def __init__(self, project_manager: ProjectManager, parent=None):
        super().__init__(parent)
        self.project_manager = project_manager
        self.setup_ui()
        self.load_projects()
        self.start_animation()
    
    def setup_ui(self):
        """Настройка интерфейса."""
        self.setWindowTitle("Project Manager")
        self.setMinimumSize(550, 500)
        self.resize(600, 560)
        
        # Apply styles
        self.setStyleSheet(MAIN_STYLE)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Header
        header = QHBoxLayout()
        
        icon_label = QLabel()
        icon_label.setPixmap(qta.icon('fa5s.cogs', color=COLORS['accent_primary']).pixmap(QSize(28, 28)))
        header.addWidget(icon_label)
        
        title_label = QLabel("Project Manager")
        title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {COLORS['text_primary']};")
        header.addWidget(title_label)
        
        header.addStretch()
        layout.addLayout(header)
        
        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        
        add_btn = QPushButton("  Add")
        add_btn.setIcon(qta.icon('fa5s.plus', color=COLORS['accent_success']))
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self.add_project)
        toolbar.addWidget(add_btn)
        
        edit_btn = QPushButton("  Edit")
        edit_btn.setIcon(qta.icon('fa5s.edit', color=COLORS['accent_primary']))
        edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_btn.clicked.connect(self.edit_project)
        toolbar.addWidget(edit_btn)
        
        delete_btn = QPushButton("  Delete")
        delete_btn.setObjectName("danger")
        delete_btn.setIcon(qta.icon('fa5s.trash-alt', color=COLORS['accent_danger']))
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.clicked.connect(self.delete_project)
        toolbar.addWidget(delete_btn)
        
        toolbar.addStretch()
        
        # Move buttons
        move_up_btn = QPushButton()
        move_up_btn.setIcon(qta.icon('fa5s.arrow-up', color=COLORS['text_secondary']))
        move_up_btn.setFixedSize(36, 36)
        move_up_btn.setToolTip("Move Up")
        move_up_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        move_up_btn.clicked.connect(self.move_up)
        toolbar.addWidget(move_up_btn)
        
        move_down_btn = QPushButton()
        move_down_btn.setIcon(qta.icon('fa5s.arrow-down', color=COLORS['text_secondary']))
        move_down_btn.setFixedSize(36, 36)
        move_down_btn.setToolTip("Move Down")
        move_down_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        move_down_btn.clicked.connect(self.move_down)
        toolbar.addWidget(move_down_btn)
        
        group_btn = QPushButton()
        group_btn.setIcon(qta.icon('fa5s.folder', color=COLORS['accent_warning']))
        group_btn.setFixedSize(36, 36)
        group_btn.setToolTip("Set Group")
        group_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        group_btn.clicked.connect(self.set_group)
        toolbar.addWidget(group_btn)
        
        layout.addLayout(toolbar)
        
        # Project list
        self.project_list = QListWidget()
        self.project_list.setFont(QFont("Segoe UI", 11))
        self.project_list.itemDoubleClicked.connect(self.edit_project)
        layout.addWidget(self.project_list)
        
        # Close button
        close_btn = QPushButton("  Close")
        close_btn.setIcon(qta.icon('fa5s.times', color=COLORS['text_secondary']))
        close_btn.setMinimumHeight(44)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
    
    def start_animation(self):
        """Анимация появления."""
        self.setWindowOpacity(0.0)
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(250)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.start()
    
    def load_projects(self):
        """Загрузить проекты в список."""
        self.project_list.clear()
        
        for project in self.project_manager.projects:
            group_prefix = f"[{project.group}]  " if project.group else ""
            item = QListWidgetItem()
            item.setText(f"  {group_prefix}{project.name}")
            item.setIcon(qta.icon('fa5s.file-code', color=COLORS['accent_secondary']))
            item.setData(Qt.ItemDataRole.UserRole, project)
            item.setToolTip(f"Server: {project.server.host}\n{project.local_folder} → {project.remote_folder}")
            self.project_list.addItem(item)
    
    def get_selected_project(self) -> Project:
        """Получить выбранный проект."""
        items = self.project_list.selectedItems()
        if items:
            return items[0].data(Qt.ItemDataRole.UserRole)
        return None
    
    def add_project(self):
        """Добавить новый проект."""
        dialog = ProjectEditorDialog(None, self.project_manager, self)
        if dialog.exec():
            self.project_manager.add_project(dialog.project)
            self.load_projects()
    
    def edit_project(self):
        """Редактировать выбранный проект."""
        project = self.get_selected_project()
        if not project:
            QMessageBox.information(self, "Info", "Please select a project to edit")
            return
        
        dialog = ProjectEditorDialog(project, self.project_manager, self)
        if dialog.exec():
            self.project_manager.update_project(dialog.project)
            self.load_projects()
    
    def delete_project(self):
        """Удалить выбранный проект."""
        project = self.get_selected_project()
        if not project:
            QMessageBox.information(self, "Info", "Please select a project to delete")
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete '{project.name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.project_manager.delete_project(project)
            self.load_projects()
    
    def move_up(self):
        """Переместить проект вверх."""
        row = self.project_list.currentRow()
        if row > 0:
            project = self.project_manager.projects[row]
            project.order = row - 1
            self.project_manager.update_project(project)
            
            other = self.project_manager.projects[row - 1]
            other.order = row
            self.project_manager.update_project(other)
            
            self.project_manager.load_all_projects()
            self.load_projects()
            self.project_list.setCurrentRow(row - 1)
    
    def move_down(self):
        """Переместить проект вниз."""
        row = self.project_list.currentRow()
        if row < len(self.project_manager.projects) - 1:
            project = self.project_manager.projects[row]
            project.order = row + 1
            self.project_manager.update_project(project)
            
            other = self.project_manager.projects[row + 1]
            other.order = row
            self.project_manager.update_project(other)
            
            self.project_manager.load_all_projects()
            self.load_projects()
            self.project_list.setCurrentRow(row + 1)
    
    def set_group(self):
        """Установить группу для проекта."""
        project = self.get_selected_project()
        if not project:
            QMessageBox.information(self, "Info", "Please select a project")
            return
        
        groups = self.project_manager.get_groups()
        groups.insert(0, "(no group)")
        
        group, ok = QInputDialog.getItem(
            self, "Select Group",
            "Choose or enter group name:",
            groups, 0, True
        )
        
        if ok:
            project.group = "" if group == "(no group)" else group
            self.project_manager.update_project(project)
            self.project_manager.load_all_projects()
            self.load_projects()
