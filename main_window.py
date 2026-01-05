"""
Main application window - Server Synchronizer - Modern High-Tech UI.
"""

import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QTreeWidget, QTreeWidgetItem, QProgressBar,
    QLabel, QMessageBox, QApplication, QFrame, QGraphicsOpacityEffect,
    QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve,
    QTimer, QSize, QParallelAnimationGroup, QSequentialAnimationGroup
)
from PyQt6.QtGui import QFont, QColor, QPalette, QLinearGradient, QPainter
import qtawesome as qta

# Импорт для Windows Taskbar Progress (доступен только на Windows)
try:
    import ctypes
    from ctypes import POINTER, c_uint64
    from comtypes import GUID, IUnknown, COMMETHOD
    from comtypes.client import GetModule
    TASKBAR_AVAILABLE = True
except ImportError:
    TASKBAR_AVAILABLE = False

from project_manager import ProjectManager, Project
from sync_engine import SyncEngine, SyncProgress
from project_editor import ProjectEditorDialog, ProjectManagerDialog
from styles import MAIN_STYLE, COLORS


class WindowsTaskbarProgress:
    """Обертка для управления прогресс-баром на панели задач Windows."""
    
    def __init__(self):
        self.hwnd = None
        self._visible = False
        self._initialized = False
        
        if TASKBAR_AVAILABLE and sys.platform == 'win32':
            try:
                # Определяем интерфейс ITaskbarList3
                class ITaskbarList3(IUnknown):
                    _iid_ = GUID('{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}')
                    _methods_ = [
                        COMMETHOD([], ctypes.HRESULT, 'HrInit'),
                        COMMETHOD([], ctypes.HRESULT, 'AddTab', 
                                  (['in'], ctypes.c_void_p, 'hwnd')),
                        COMMETHOD([], ctypes.HRESULT, 'DeleteTab',
                                  (['in'], ctypes.c_void_p, 'hwnd')),
                        COMMETHOD([], ctypes.HRESULT, 'ActivateTab',
                                  (['in'], ctypes.c_void_p, 'hwnd')),
                        COMMETHOD([], ctypes.HRESULT, 'SetActiveAlt',
                                  (['in'], ctypes.c_void_p, 'hwnd')),
                        COMMETHOD([], ctypes.HRESULT, 'MarkFullscreenWindow',
                                  (['in'], ctypes.c_void_p, 'hwnd'),
                                  (['in'], ctypes.c_int, 'fFullscreen')),
                        COMMETHOD([], ctypes.HRESULT, 'SetProgressValue',
                                  (['in'], ctypes.c_void_p, 'hwnd'),
                                  (['in'], c_uint64, 'ullCompleted'),
                                  (['in'], c_uint64, 'ullTotal')),
                        COMMETHOD([], ctypes.HRESULT, 'SetProgressState',
                                  (['in'], ctypes.c_void_p, 'hwnd'),
                                  (['in'], ctypes.c_int, 'tbpFlags')),
                    ]
                
                # Создаем экземпляр
                from comtypes.client import CreateObject
                self.taskbar = CreateObject('{56FDF344-FD6D-11d0-958A-006097C9A090}', interface=ITaskbarList3)
                self.taskbar.HrInit()
                self._initialized = True
            except Exception as e:
                print(f"Failed to initialize taskbar progress: {e}")
                self._initialized = False
        else:
            self._initialized = False
    
    def set_window(self, hwnd):
        """Установить handle окна."""
        self.hwnd = hwnd
    
    def set_visible(self, visible: bool):
        """Показать/скрыть прогресс-бар."""
        self._visible = visible
        if self._initialized and self.hwnd:
            try:
                if visible:
                    self.taskbar.SetProgressState(self.hwnd, 0x2)  # TBPF_NORMAL
                else:
                    self.taskbar.SetProgressState(self.hwnd, 0x0)  # TBPF_NOPROGRESS
            except:
                pass
    
    def set_value(self, value: int):
        """Установить значение прогресса (0-100)."""
        if self._initialized and self.hwnd and self._visible:
            try:
                self.taskbar.SetProgressValue(self.hwnd, value, 100)
            except:
                pass
    
    def resume(self):
        """Возобновить прогресс (зеленый)."""
        if self._initialized and self.hwnd:
            try:
                self.taskbar.SetProgressState(self.hwnd, 0x2)  # TBPF_NORMAL
            except:
                pass
    
    def stop(self):
        """Остановить прогресс (красный)."""
        if self._initialized and self.hwnd:
            try:
                self.taskbar.SetProgressState(self.hwnd, 0x4)  # TBPF_ERROR
            except:
                pass


class AnimatedButton(QPushButton):
    """Кнопка с анимацией при наведении."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._animation = QPropertyAnimation(self, b"geometry")
        self._animation.setDuration(100)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)


class GlowingFrame(QFrame):
    """Рамка с эффектом свечения."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("glowFrame")
        self._glow_opacity = 0.0
    
    def paintEvent(self, event):
        super().paintEvent(event)
        if self._glow_opacity > 0:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            gradient = QLinearGradient(0, 0, self.width(), 0)
            gradient.setColorAt(0, QColor(88, 166, 255, int(50 * self._glow_opacity)))
            gradient.setColorAt(0.5, QColor(163, 113, 247, int(50 * self._glow_opacity)))
            gradient.setColorAt(1, QColor(57, 211, 83, int(50 * self._glow_opacity)))
            painter.setBrush(gradient)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 16, 16)


class SyncWorker(QThread):
    """Поток для выполнения синхронизации."""
    progress_updated = pyqtSignal(object)
    finished_sync = pyqtSignal(bool)
    
    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.engine: SyncEngine = None
    
    def run(self):
        self.engine = SyncEngine(self.project, self._on_progress)
        result = self.engine.sync()
        self.finished_sync.emit(result)
    
    def _on_progress(self, progress: SyncProgress):
        self.progress_updated.emit(progress)
    
    def cancel(self):
        if self.engine:
            self.engine.cancel()


class LogWidget(QFrame):
    """Виджет лога с терминальным стилем."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Terminal header
        header = QFrame()
        header.setFixedHeight(32)
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_light']};
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid {COLORS['border']};
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 0, 12, 0)
        
        # Dots like in macOS
        for color in ['#FF5F56', '#FFBD2E', '#27C93F']:
            dot = QLabel()
            dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"""
                background-color: {color};
                border-radius: 6px;
            """)
            header_layout.addWidget(dot)
        
        header_layout.addSpacing(12)
        
        terminal_label = QLabel("Output")
        terminal_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        header_layout.addWidget(terminal_label)
        header_layout.addStretch()
        
        layout.addWidget(header)
        
        # Terminal body
        from PyQt6.QtWidgets import QTextEdit
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Cascadia Code", 10))
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS['bg_dark']};
                border: none;
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
                padding: 12px;
                color: {COLORS['accent_cyan']};
            }}
        """)
        layout.addWidget(self.log_text)
        
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg_dark']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
    
    def append(self, message: str):
        self.log_text.append(message)
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def clear(self):
        self.log_text.clear()


class MainWindow(QMainWindow):
    """Главное окно приложения."""
    
    def __init__(self):
        super().__init__()
        self.project_manager = ProjectManager()
        self.current_worker: SyncWorker = None
        self.taskbar_progress = WindowsTaskbarProgress()
        self.setup_ui()
        self.load_projects()
        self.start_intro_animation()
    
    def setup_ui(self):
        """Настройка интерфейса."""
        self.setWindowTitle("Server Synchronizer")
        self.setMinimumSize(850, 650)
        self.resize(950, 720)
        
        # Apply main style
        self.setStyleSheet(MAIN_STYLE)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)
        
        # ========== HEADER ==========
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        # Logo and title
        logo_layout = QHBoxLayout()
        logo_layout.setSpacing(16)
        
        # Icon
        logo_icon = QLabel()
        logo_icon.setPixmap(qta.icon('fa5s.rocket', color=COLORS['accent_primary']).pixmap(QSize(40, 40)))
        logo_layout.addWidget(logo_icon)
        
        # Text
        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)
        
        title = QLabel("Server Synchronizer")
        title.setObjectName("title")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title_layout.addWidget(title)
        
        subtitle = QLabel("Deploy your projects with one click")
        subtitle.setObjectName("subtitle")
        title_layout.addWidget(subtitle)
        
        logo_layout.addLayout(title_layout)
        header_layout.addLayout(logo_layout)
        
        header_layout.addStretch()
        
        # Settings button
        self.settings_btn = QPushButton()
        self.settings_btn.setIcon(qta.icon('fa5s.cog', color=COLORS['text_secondary']))
        self.settings_btn.setIconSize(QSize(20, 20))
        self.settings_btn.setFixedSize(44, 44)
        self.settings_btn.setToolTip("Управление проектами")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.clicked.connect(self.open_project_manager)
        header_layout.addWidget(self.settings_btn)
        
        main_layout.addWidget(header_widget)
        
        # ========== CONTENT ==========
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)
        
        # Left panel - project list
        left_panel = QFrame()
        left_panel.setObjectName("leftPanel")
        left_panel.setStyleSheet(f"""
            QFrame#leftPanel {{
                background-color: {COLORS['bg_card']};
                border: 1px solid {COLORS['border']};
                border-radius: 16px;
            }}
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)
        
        # List header
        projects_header = QHBoxLayout()
        
        projects_icon = QLabel()
        projects_icon.setPixmap(qta.icon('fa5s.folder-open', color=COLORS['accent_primary']).pixmap(QSize(18, 18)))
        projects_header.addWidget(projects_icon)
        
        projects_title = QLabel("Projects")
        projects_title.setFont(QFont("Segoe UI", 13, QFont.Weight.DemiBold))
        projects_title.setStyleSheet(f"color: {COLORS['text_primary']};")
        projects_header.addWidget(projects_title)
        
        projects_header.addStretch()
        
        # Add button
        add_btn = QPushButton()
        add_btn.setIcon(qta.icon('fa5s.plus', color=COLORS['accent_success']))
        add_btn.setIconSize(QSize(14, 14))
        add_btn.setFixedSize(32, 32)
        add_btn.setToolTip("Добавить проект")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self.add_new_project)
        projects_header.addWidget(add_btn)
        
        left_layout.addLayout(projects_header)
        
        # Project tree
        self.project_tree = QTreeWidget()
        self.project_tree.setHeaderHidden(True)
        self.project_tree.setFont(QFont("Segoe UI", 11))
        self.project_tree.setMinimumWidth(320)
        self.project_tree.setIndentation(20)
        self.project_tree.setRootIsDecorated(True)  # Show expand/collapse buttons
        self.project_tree.setExpandsOnDoubleClick(False)
        self.project_tree.itemDoubleClicked.connect(self.on_project_double_click)
        self.project_tree.itemClicked.connect(self.on_project_selected)
        
        # Remove system selection highlight (blue rectangle)
        palette = self.project_tree.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor("transparent"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(COLORS['text_primary']))
        self.project_tree.setPalette(palette)
        
        left_layout.addWidget(self.project_tree)
        
        content_layout.addWidget(left_panel, 2)  # Increased left panel weight
        
        # Right panel - details and actions
        right_panel = QFrame()
        right_panel.setObjectName("rightPanel")
        right_panel.setStyleSheet(f"""
            QFrame#rightPanel {{
                background-color: {COLORS['bg_card']};
                border: 1px solid {COLORS['border']};
                border-radius: 16px;
            }}
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(16)
        
        # Selected project info
        self.project_info = QFrame()
        self.project_info.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(88, 166, 255, 0.1), stop:1 rgba(163, 113, 247, 0.1));
                border: 1px solid rgba(88, 166, 255, 0.2);
                border-radius: 12px;
                padding: 16px;
            }}
        """)
        info_layout = QVBoxLayout(self.project_info)
        info_layout.setSpacing(8)
        
        self.selected_project_name = QLabel("Select a project")
        self.selected_project_name.setFont(QFont("Segoe UI", 16, QFont.Weight.DemiBold))
        self.selected_project_name.setStyleSheet(f"color: {COLORS['text_primary']}; background: transparent;")
        info_layout.addWidget(self.selected_project_name)
        
        self.selected_project_details = QLabel("Choose a project from the list to start deployment")
        self.selected_project_details.setStyleSheet(f"color: {COLORS['text_secondary']}; background: transparent; font-size: 12px;")
        self.selected_project_details.setWordWrap(True)
        info_layout.addWidget(self.selected_project_details)
        
        right_layout.addWidget(self.project_info)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(12)
        
        self.sync_btn = QPushButton("  Deploy")
        self.sync_btn.setObjectName("success")
        self.sync_btn.setIcon(qta.icon('fa5s.cloud-upload-alt', color='white'))
        self.sync_btn.setIconSize(QSize(18, 18))
        self.sync_btn.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        self.sync_btn.setMinimumHeight(50)
        self.sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sync_btn.clicked.connect(self.start_sync)
        actions_layout.addWidget(self.sync_btn, 2)
        
        self.cancel_btn = QPushButton("  Cancel")
        self.cancel_btn.setObjectName("danger")
        self.cancel_btn.setIcon(qta.icon('fa5s.stop-circle', color=COLORS['accent_danger']))
        self.cancel_btn.setIconSize(QSize(16, 16))
        self.cancel_btn.setFont(QFont("Segoe UI", 11))
        self.cancel_btn.setMinimumHeight(50)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.cancel_sync)
        actions_layout.addWidget(self.cancel_btn, 1)
        
        right_layout.addLayout(actions_layout)
        
        # Progress bar
        progress_frame = QFrame()
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        
        self.status_label = QLabel("Ready to deploy")
        self.status_label.setObjectName("status")
        progress_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(20)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        progress_layout.addWidget(self.progress_bar)
        
        right_layout.addWidget(progress_frame)
        
        # Log
        self.log_widget = LogWidget()
        self.log_widget.setMinimumHeight(180)
        right_layout.addWidget(self.log_widget)
        
        content_layout.addWidget(right_panel, 3)  # Increased right panel weight
        main_layout.addLayout(content_layout)
        
        # ========== FOOTER ==========
        footer = QHBoxLayout()
        
        version_label = QLabel("v1.0.0")
        version_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        footer.addWidget(version_label)
        
        footer.addStretch()
        
        # Status indicators
        self.status_indicator = QLabel()
        self.status_indicator.setPixmap(qta.icon('fa5s.circle', color=COLORS['accent_success']).pixmap(QSize(10, 10)))
        footer.addWidget(self.status_indicator)
        
        status_text = QLabel("Ready")
        status_text.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        footer.addWidget(status_text)
        
        main_layout.addLayout(footer)
    
    def showEvent(self, event):
        """Событие показа окна - инициализация прогресс-бара панели задач."""
        super().showEvent(event)
        # Получаем window handle и устанавливаем его для прогресс-бара
        if sys.platform == 'win32' and self.windowHandle():
            hwnd = int(self.windowHandle().winId())
            self.taskbar_progress.set_window(hwnd)
    
    def start_intro_animation(self):
        """Animation on startup."""
        # Initial opacity
        self.setWindowOpacity(0.0)
        
        # Fade-in animation
        self.fade_animation = QPropertyAnimation(self, b"windowOpacity")
        self.fade_animation.setDuration(400)
        self.fade_animation.setStartValue(0.0)
        self.fade_animation.setEndValue(1.0)
        self.fade_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_animation.start()
    
    def load_projects(self):
        """Load projects into tree."""
        self.project_tree.clear()
        projects = self.project_manager.load_all_projects()
        
        # Group projects
        groups: dict[str, list[Project]] = {}
        ungrouped: list[Project] = []
        
        for project in projects:
            if project.group:
                if project.group not in groups:
                    groups[project.group] = []
                groups[project.group].append(project)
            else:
                ungrouped.append(project)
        
        # Add groups
        for group_name, group_projects in sorted(groups.items()):
            group_item = QTreeWidgetItem(self.project_tree)
            group_item.setText(0, f"  {group_name}")
            group_item.setIcon(0, qta.icon('fa5s.folder', color=COLORS['accent_warning']))
            group_item.setFont(0, QFont("Segoe UI", 11, QFont.Weight.Medium))
            group_item.setExpanded(True)
            group_item.setData(0, Qt.ItemDataRole.UserRole, None)
            
            for project in group_projects:
                proj_item = QTreeWidgetItem(group_item)
                proj_item.setText(0, f"  {project.name}")
                proj_item.setIcon(0, qta.icon('fa5s.file-code', color=COLORS['accent_secondary']))
                proj_item.setData(0, Qt.ItemDataRole.UserRole, project)
                proj_item.setToolTip(0, f"{project.local_folder} → {project.server.host}:{project.remote_folder}")
        
        # Add ungrouped projects
        for project in ungrouped:
            proj_item = QTreeWidgetItem(self.project_tree)
            proj_item.setText(0, f"  {project.name}")
            proj_item.setIcon(0, qta.icon('fa5s.file-code', color=COLORS['accent_secondary']))
            proj_item.setData(0, Qt.ItemDataRole.UserRole, project)
            proj_item.setToolTip(0, f"{project.local_folder} → {project.server.host}:{project.remote_folder}")
        
        if not projects:
            empty_item = QTreeWidgetItem(self.project_tree)
            empty_item.setText(0, "  No projects yet")
            empty_item.setIcon(0, qta.icon('fa5s.info-circle', color=COLORS['text_muted']))
            empty_item.setForeground(0, QColor(COLORS['text_muted']))
            empty_item.setData(0, Qt.ItemDataRole.UserRole, None)
    
    def get_selected_project(self) -> Project:
        """Получить выбранный проект."""
        items = self.project_tree.selectedItems()
        if items:
            return items[0].data(0, Qt.ItemDataRole.UserRole)
        return None
    
    def on_project_selected(self, item: QTreeWidgetItem, column: int):
        """Обработка выбора проекта."""
        project = item.data(0, Qt.ItemDataRole.UserRole)
        if project:
            self.selected_project_name.setText(project.name)
            details = f"📁 {project.local_folder}\n🌐 {project.server.host}:{project.remote_folder}"
            if project.post_sync_command:
                details += f"\n⚡ {project.post_sync_command}"
            self.selected_project_details.setText(details)
        else:
            self.selected_project_name.setText("Select a project")
            self.selected_project_details.setText("Choose a project from the list to start deployment")
    
    def on_project_double_click(self, item: QTreeWidgetItem, column: int):
        """Обработка двойного клика - быстрая синхронизация."""
        project = item.data(0, Qt.ItemDataRole.UserRole)
        if project:
            self.start_sync()
    
    def add_new_project(self):
        """Добавить новый проект."""
        dialog = ProjectEditorDialog(None, self.project_manager, self)
        if dialog.exec():
            self.project_manager.add_project(dialog.project)
            self.load_projects()
    
    def start_sync(self):
        """Начать синхронизацию."""
        project = self.get_selected_project()
        if not project:
            QMessageBox.warning(self, "Warning", "Please select a project to deploy")
            return
        
        # Check required fields
        if not project.local_folder:
            QMessageBox.warning(self, "Error", "Local folder is not specified")
            return
        if not project.remote_folder:
            QMessageBox.warning(self, "Error", "Remote folder is not specified")
            return
        if not project.server.host:
            QMessageBox.warning(self, "Error", "Server host is not specified")
            return
        
        # Reset UI
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(100)
        self.log_widget.clear()
        self.log(f"🚀 Starting deployment: {project.name}")
        self.log(f"📁 {project.local_folder} → {project.server.host}:{project.remote_folder}")
        
        # Animate button
        self.sync_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.settings_btn.setEnabled(False)
        
        # Change status indicator
        self.status_indicator.setPixmap(qta.icon('fa5s.circle', color=COLORS['accent_warning']).pixmap(QSize(10, 10)))
        
        # Показать прогресс-бар на панели задач
        self.taskbar_progress.set_visible(True)
        self.taskbar_progress.set_value(0)
        self.taskbar_progress.resume()
        
        # Start synchronization
        self.current_worker = SyncWorker(project)
        self.current_worker.progress_updated.connect(self.on_progress_updated)
        self.current_worker.finished_sync.connect(self.on_sync_finished)
        self.current_worker.start()
    
    def cancel_sync(self):
        """Отменить синхронизацию."""
        if self.current_worker:
            self.current_worker.cancel()
            self.log("⚠️ Cancelling deployment...")
    
    def on_progress_updated(self, progress: SyncProgress):
        """Обновление прогресса."""
        self.progress_bar.setMaximum(max(progress.total_files, 1))
        self.progress_bar.setValue(progress.processed_files)
        self.status_label.setText(progress.status)
        
        # Обновить прогресс-бар на панели задач
        percent = progress.progress_percent
        self.taskbar_progress.set_value(percent)
    
    def on_sync_finished(self, success: bool):
        """Синхронизация завершена."""
        self.sync_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.settings_btn.setEnabled(True)
        
        if success:
            self.log("✅ Deployment completed successfully!")
            self.status_label.setText("✅ Deployment successful!")
            self.status_label.setStyleSheet(f"color: {COLORS['accent_success']}; font-weight: bold;")
            self.status_indicator.setPixmap(qta.icon('fa5s.circle', color=COLORS['accent_success']).pixmap(QSize(10, 10)))
            
            # Прогресс-бар панели задач - успех
            self.taskbar_progress.set_value(100)
            # Скрыть прогресс-бар через 2 секунды
            QTimer.singleShot(2000, lambda: self.taskbar_progress.set_visible(False))
            
            # Success animation
            self.flash_success()
        else:
            self.log("❌ Deployment failed")
            self.status_label.setText("❌ Deployment failed")
            self.status_label.setStyleSheet(f"color: {COLORS['accent_danger']}; font-weight: bold;")
            self.status_indicator.setPixmap(qta.icon('fa5s.circle', color=COLORS['accent_danger']).pixmap(QSize(10, 10)))
            
            # Прогресс-бар панели задач - ошибка
            self.taskbar_progress.stop()
            # Скрыть прогресс-бар через 2 секунды
            QTimer.singleShot(2000, lambda: self.taskbar_progress.set_visible(False))
            
            # Show errors
            if self.current_worker and self.current_worker.engine:
                for error in self.current_worker.engine.progress.errors:
                    self.log(f"❌ {error}")
        
        self.current_worker = None
        
        # Reset style after 3 seconds
        QTimer.singleShot(3000, self.reset_status_style)
    
    def reset_status_style(self):
        """Сбросить стиль статуса."""
        self.status_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
    
    def flash_success(self):
        """Анимация успешного завершения."""
        original_style = self.project_info.styleSheet()
        success_style = f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(63, 185, 80, 0.2), stop:1 rgba(57, 211, 83, 0.2));
                border: 1px solid rgba(63, 185, 80, 0.4);
                border-radius: 12px;
                padding: 16px;
            }}
        """
        self.project_info.setStyleSheet(success_style)
        QTimer.singleShot(1500, lambda: self.project_info.setStyleSheet(original_style))
    
    def log(self, message: str):
        """Добавить сообщение в лог."""
        self.log_widget.append(message)
    
    def open_project_manager(self):
        """Открыть менеджер проектов."""
        dialog = ProjectManagerDialog(self.project_manager, self)
        dialog.exec()
        self.load_projects()


def run_app():
    """Запустить приложение."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Dark palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(COLORS['bg_dark']))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(COLORS['text_primary']))
    palette.setColor(QPalette.ColorRole.Base, QColor(COLORS['bg_medium']))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(COLORS['bg_light']))
    palette.setColor(QPalette.ColorRole.Text, QColor(COLORS['text_primary']))
    palette.setColor(QPalette.ColorRole.Button, QColor(COLORS['bg_light']))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(COLORS['text_primary']))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(COLORS['accent_primary']))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor('white'))
    app.setPalette(palette)
    
    # Show master password dialog
    from master_password_dialog import show_master_password_dialog
    if not show_master_password_dialog():
        sys.exit(0)  # User cancelled input
    
    window = MainWindow()
    window.showMaximized()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
