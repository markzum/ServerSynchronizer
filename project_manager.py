"""
Project management module - loading, saving, validating YAML configurations.
Passwords are encrypted using master password.
"""

import os
import yaml
import uuid
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path

from crypto import password_manager


@dataclass
class ServerConfig:
    """Server configuration for connection."""
    host: str = ""
    port: int = 22
    username: str = ""
    auth_method: str = "password"
    password: str = ""
    private_key_path: str = ""


@dataclass
class Project:
    """Project class for synchronization."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    local_folder: str = ""
    remote_folder: str = ""
    exclude_patterns: list = field(default_factory=list)
    post_sync_command: str = ""
    server: ServerConfig = field(default_factory=ServerConfig)
    group: str = ""  # For project grouping
    order: int = 0   # For sorting
    
    def to_dict(self, encrypt_password: bool = True) -> dict:
        """Convert project to dictionary for saving."""
        # Encrypt password if manager is unlocked
        password = self.server.password
        if (
            self.server.auth_method == 'password'
            and encrypt_password
            and password
            and password_manager.is_unlocked()
        ):
            if not password_manager.is_encrypted(password):
                password = password_manager.encrypt(password)
        
        return {
            'id': self.id,
            'name': self.name,
            'local_folder': self.local_folder,
            'remote_folder': self.remote_folder,
            'exclude_patterns': self.exclude_patterns,
            'post_sync_command': self.post_sync_command,
            'server': {
                'host': self.server.host,
                'port': self.server.port,
                'username': self.server.username,
                'auth_method': self.server.auth_method,
                'password': password,
                'private_key_path': self.server.private_key_path,
            },
            'group': self.group,
            'order': self.order,
        }
    
    @classmethod
    def from_dict(cls, data: dict, decrypt_password: bool = True) -> 'Project':
        """Create project from dictionary."""
        server_data = data.get('server', {})
        auth_method = server_data.get('auth_method')
        if not auth_method:
            auth_method = 'private_key' if server_data.get('private_key_path') else 'password'
        if auth_method not in ('password', 'private_key'):
            auth_method = 'password'
        
        # Decrypt password if it's encrypted
        password = server_data.get('password', '')
        if (
            auth_method == 'password'
            and decrypt_password
            and password
            and password_manager.is_unlocked()
        ):
            if password_manager.is_encrypted(password):
                try:
                    password = password_manager.decrypt(password)
                except RuntimeError:
                    password = ''  # Failed to decrypt
        
        server = ServerConfig(
            host=server_data.get('host', ''),
            port=server_data.get('port', 22),
            username=server_data.get('username', ''),
            auth_method=auth_method,
            password=password,
            private_key_path=server_data.get('private_key_path', ''),
        )
        return cls(
            id=data.get('id', str(uuid.uuid4())[:8]),
            name=data.get('name', ''),
            local_folder=data.get('local_folder', ''),
            remote_folder=data.get('remote_folder', ''),
            exclude_patterns=data.get('exclude_patterns', []),
            post_sync_command=data.get('post_sync_command', ''),
            server=server,
            group=data.get('group', ''),
            order=data.get('order', 0),
        )


class ProjectManager:
    """Manager for working with projects."""
    
    def __init__(self, projects_dir: str = "Projects"):
        self.projects_dir = Path(projects_dir)
        self.projects_dir.mkdir(exist_ok=True)
        self.projects: list[Project] = []
    
    def load_all_projects(self) -> list[Project]:
        """Load all projects from folder."""
        self.projects = []
        
        for yaml_file in self.projects_dir.glob("*.yaml"):
            try:
                project = self.load_project(yaml_file)
                if project:
                    self.projects.append(project)
            except Exception as e:
                print(f"Error loading {yaml_file}: {e}")
        
        # Sort by order and groups
        self.projects.sort(key=lambda p: (p.group, p.order, p.name))
        return self.projects
    
    def load_project(self, filepath: Path) -> Optional[Project]:
        """Load one project from file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if data:
                    return Project.from_dict(data)
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
        return None
    
    def save_project(self, project: Project) -> bool:
        """Save project to file."""
        try:
            filename = self._sanitize_filename(project.name or project.id)
            filepath = self.projects_dir / f"{filename}.yaml"
            
            with open(filepath, 'w', encoding='utf-8') as f:
                yaml.dump(project.to_dict(), f, allow_unicode=True, default_flow_style=False, sort_keys=False)
            return True
        except Exception as e:
            print(f"Error saving project: {e}")
            return False
    
    def delete_project(self, project: Project) -> bool:
        """Delete project (file and from list)."""
        try:
            # Find project file
            for yaml_file in self.projects_dir.glob("*.yaml"):
                loaded = self.load_project(yaml_file)
                if loaded and loaded.id == project.id:
                    yaml_file.unlink()
                    break
            
            # Remove from list
            self.projects = [p for p in self.projects if p.id != project.id]
            return True
        except Exception as e:
            print(f"Error deleting project: {e}")
            return False
    
    def add_project(self, project: Project) -> bool:
        """Add new project."""
        self.projects.append(project)
        return self.save_project(project)
    
    def update_project(self, project: Project) -> bool:
        """Update existing project."""
        # Find and delete old file if name changed
        for yaml_file in self.projects_dir.glob("*.yaml"):
            loaded = self.load_project(yaml_file)
            if loaded and loaded.id == project.id:
                yaml_file.unlink()
                break
        
        # Update in list
        for i, p in enumerate(self.projects):
            if p.id == project.id:
                self.projects[i] = project
                break
        
        return self.save_project(project)
    
    def get_groups(self) -> list[str]:
        """Get list of all groups."""
        groups = set()
        for project in self.projects:
            if project.group:
                groups.add(project.group)
        return sorted(groups)
    
    def _sanitize_filename(self, name: str) -> str:
        """Clean name for use as filename."""
        # Replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        return name.strip() or 'project'

