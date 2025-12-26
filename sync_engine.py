"""
File synchronization module via SFTP and command execution via SSH.
"""

import os
import hashlib
import stat
from pathlib import Path
from typing import Callable, Optional
import paramiko
import pathspec

from project_manager import Project


class SyncProgress:
    """Class for tracking synchronization progress."""
    
    def __init__(self):
        self.total_files: int = 0
        self.processed_files: int = 0
        self.current_file: str = ""
        self.skipped_files: int = 0
        self.uploaded_files: int = 0
        self.errors: list[str] = []
        self.status: str = "Preparing..."
    
    @property
    def progress_percent(self) -> int:
        if self.total_files == 0:
            return 0
        return int((self.processed_files / self.total_files) * 100)


class SyncEngine:
    """File synchronization engine."""
    
    def __init__(self, project: Project, progress_callback: Optional[Callable[[SyncProgress], None]] = None):
        self.project = project
        self.progress_callback = progress_callback
        self.progress = SyncProgress()
        self.ssh_client: Optional[paramiko.SSHClient] = None
        self.sftp_client: Optional[paramiko.SFTPClient] = None
        self._cancelled = False
    
    def cancel(self):
        """Cancel synchronization."""
        self._cancelled = True
    
    def _update_progress(self):
        """Update progress."""
        if self.progress_callback:
            self.progress_callback(self.progress)
    
    def _calculate_file_hash(self, filepath: str) -> str:
        """Calculate MD5 hash of file."""
        hash_md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _get_remote_file_hash(self, remote_path: str) -> Optional[str]:
        """Get MD5 hash of remote file."""
        try:
            # Try using md5sum on server
            stdin, stdout, stderr = self.ssh_client.exec_command(f'md5sum "{remote_path}" 2>/dev/null')
            result = stdout.read().decode().strip()
            if result:
                return result.split()[0]
        except:
            pass
        return None
    
    def _should_exclude(self, rel_path: str, spec: pathspec.PathSpec) -> bool:
        """Check if file should be excluded."""
        # Normalize path for pathspec
        normalized = rel_path.replace('\\', '/')
        return spec.match_file(normalized)
    
    def _ensure_remote_dir(self, remote_dir: str):
        """Create directory on server if doesn't exist."""
        dirs_to_create = []
        current = remote_dir
        
        while current and current != '/':
            try:
                self.sftp_client.stat(current)
                break
            except FileNotFoundError:
                dirs_to_create.append(current)
                current = os.path.dirname(current)
        
        for dir_path in reversed(dirs_to_create):
            try:
                self.sftp_client.mkdir(dir_path)
            except OSError:
                pass  # Directory already exists
    
    def _collect_files(self, local_folder: str, spec: pathspec.PathSpec) -> list[tuple[str, str]]:
        """Collect list of files for synchronization."""
        files = []
        local_path = Path(local_folder)
        
        for root, dirs, filenames in os.walk(local_folder):
            # Filter directories to not enter excluded ones
            rel_root = os.path.relpath(root, local_folder)
            if rel_root == '.':
                rel_root = ''
            
            dirs[:] = [d for d in dirs if not self._should_exclude(
                os.path.join(rel_root, d).replace('\\', '/') + '/',
                spec
            )]
            
            for filename in filenames:
                filepath = os.path.join(root, filename)
                rel_path = os.path.relpath(filepath, local_folder)
                
                if not self._should_exclude(rel_path, spec):
                    files.append((filepath, rel_path))
        
        return files
    
    def connect(self) -> bool:
        """Establish connection to server."""
        try:
            self.progress.status = f"Connecting to {self.project.server.host}..."
            self._update_progress()
            
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            self.ssh_client.connect(
                hostname=self.project.server.host,
                port=self.project.server.port,
                username=self.project.server.username,
                password=self.project.server.password,
                timeout=30
            )
            
            self.sftp_client = self.ssh_client.open_sftp()
            return True
            
        except Exception as e:
            self.progress.errors.append(f"Connection error: {str(e)}")
            self.progress.status = f"Connection error: {str(e)}"
            self._update_progress()
            return False
    
    def disconnect(self):
        """Close connection."""
        if self.sftp_client:
            self.sftp_client.close()
        if self.ssh_client:
            self.ssh_client.close()
    
    def sync(self) -> bool:
        """Perform synchronization."""
        if not self.connect():
            return False
        
        try:
            # Create specification for exclusions
            patterns = self.project.exclude_patterns or []
            spec = pathspec.PathSpec.from_lines('gitwildmatch', patterns)
            
            # Collect files
            self.progress.status = "Scanning files..."
            self._update_progress()
            
            files = self._collect_files(self.project.local_folder, spec)
            self.progress.total_files = len(files)
            self._update_progress()
            
            # Synchronize each file
            for local_path, rel_path in files:
                if self._cancelled:
                    self.progress.status = "Cancelled"
                    self._update_progress()
                    return False
                
                self.progress.current_file = rel_path
                self.progress.status = f"Checking: {rel_path}"
                self._update_progress()
                
                # Form remote path
                remote_path = os.path.join(
                    self.project.remote_folder, 
                    rel_path
                ).replace('\\', '/')
                
                # Check hash
                local_hash = self._calculate_file_hash(local_path)
                remote_hash = self._get_remote_file_hash(remote_path)
                
                if local_hash == remote_hash:
                    self.progress.skipped_files += 1
                else:
                    # Create directory if needed
                    remote_dir = os.path.dirname(remote_path)
                    self._ensure_remote_dir(remote_dir)
                    
                    # Upload file
                    self.progress.status = f"Uploading: {rel_path}"
                    self._update_progress()
                    
                    try:
                        self.sftp_client.put(local_path, remote_path)
                        self.progress.uploaded_files += 1
                    except Exception as e:
                        self.progress.errors.append(f"Upload error {rel_path}: {str(e)}")
                
                self.progress.processed_files += 1
                self._update_progress()
            
            # Execute command after synchronization
            if self.project.post_sync_command and not self._cancelled:
                self.progress.status = f"Executing command: {self.project.post_sync_command}"
                self._update_progress()
                
                try:
                    stdin, stdout, stderr = self.ssh_client.exec_command(
                        self.project.post_sync_command,
                        timeout=60
                    )
                    exit_status = stdout.channel.recv_exit_status()
                    
                    if exit_status != 0:
                        error_msg = stderr.read().decode()
                        self.progress.errors.append(f"Command finished with error: {error_msg}")
                except Exception as e:
                    self.progress.errors.append(f"Command execution error: {str(e)}")
            
            # Final status
            if self.progress.errors:
                self.progress.status = f"Completed with errors ({len(self.progress.errors)})"
            else:
                self.progress.status = f"Done! Uploaded: {self.progress.uploaded_files}, skipped: {self.progress.skipped_files}"
            self._update_progress()
            
            return len(self.progress.errors) == 0
            
        except Exception as e:
            self.progress.errors.append(f"Synchronization error: {str(e)}")
            self.progress.status = f"Error: {str(e)}"
            self._update_progress()
            return False
        finally:
            self.disconnect()

