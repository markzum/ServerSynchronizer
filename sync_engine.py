"""
File synchronization module via SFTP and command execution via SSH.
"""

import os
import hashlib
import stat
from pathlib import Path
from typing import Callable, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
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
        self._progress_lock = threading.Lock()
        self._max_workers = min(8, (os.cpu_count() or 1) * 2)  # Оптимальное количество потоков
    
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
    
    def _calculate_file_hash_safe(self, filepath: str) -> tuple[str, Optional[str]]:
        """Calculate MD5 hash of file (thread-safe version)."""
        try:
            return filepath, self._calculate_file_hash(filepath)
        except Exception as e:
            return filepath, None
    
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
    
    def _get_remote_file_hash_safe(self, remote_path: str, ssh_client: paramiko.SSHClient) -> tuple[str, Optional[str]]:
        """Get MD5 hash of remote file (thread-safe version with own SSH client)."""
        try:
            stdin, stdout, stderr = ssh_client.exec_command(f'md5sum "{remote_path}" 2>/dev/null')
            result = stdout.read().decode().strip()
            if result:
                return remote_path, result.split()[0]
        except:
            pass
        return remote_path, None
    
    def _create_ssh_client(self) -> paramiko.SSHClient:
        """Create a new SSH client for thread."""
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(**self._build_connect_kwargs())
        return ssh

    def _build_connect_kwargs(self) -> dict:
        """Build connection kwargs for Paramiko based on auth method."""
        kwargs = {
            'hostname': self.project.server.host,
            'port': self.project.server.port,
            'username': self.project.server.username,
            'timeout': 30,
        }

        if self.project.server.auth_method == 'private_key':
            key_path = os.path.expandvars(os.path.expanduser(self.project.server.private_key_path or ''))
            if not key_path:
                raise ValueError('Private key path is not specified')
            if not os.path.isfile(key_path):
                raise FileNotFoundError(f'Private key file not found: {key_path}')

            kwargs.update({
                'key_filename': key_path,
                'look_for_keys': False,
                'allow_agent': False,
            })
        else:
            kwargs['password'] = self.project.server.password

        return kwargs
    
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
            
            self.ssh_client.connect(**self._build_connect_kwargs())
            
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
            # Progress units: local hash + remote hash + (upload or skip) per file
            with self._progress_lock:
                self.progress.total_files = len(files) * 3
                self.progress.processed_files = 0
                self.progress.skipped_files = 0
                self.progress.uploaded_files = 0
                self.progress.current_file = ""
            self._update_progress()
            
            # Calculate local hashes in parallel
            self.progress.status = "Calculating local file hashes..."
            self._update_progress()
            
            local_hashes = {}
            completed_count = 0
            with ThreadPoolExecutor(max_workers=self._max_workers) as executor:
                futures = {
                    executor.submit(self._calculate_file_hash_safe, local_path): (local_path, rel_path)
                    for local_path, rel_path in files
                }
                
                for future in as_completed(futures):
                    if self._cancelled:
                        executor.shutdown(wait=False, cancel_futures=True)
                        self.progress.status = "Cancelled"
                        self._update_progress()
                        return False
                    
                    local_path, rel_path = futures[future]
                    filepath, file_hash = future.result()
                    if file_hash:
                        local_hashes[filepath] = file_hash
                    
                    # Update progress incrementally
                    completed_count += 1
                    with self._progress_lock:
                        self.progress.current_file = rel_path
                        self.progress.processed_files += 1
                        self.progress.status = f"Calculating hashes: {completed_count}/{len(files)}"
                    self._update_progress()
            
            # Get remote hashes in parallel
            self.progress.status = "Checking remote files..."
            self._update_progress()
            
            remote_hashes = {}
            path_mapping = {}  # remote_path -> (local_path, rel_path)
            
            for local_path, rel_path in files:
                remote_path = os.path.join(
                    self.project.remote_folder,
                    rel_path
                ).replace('\\', '/')
                path_mapping[remote_path] = (local_path, rel_path)
            
            # Create SSH clients pool for parallel remote hash checks
            ssh_clients = []
            try:
                # Create multiple SSH connections for parallel work
                num_connections = min(4, self._max_workers)  # Limit connections to server
                for _ in range(num_connections):
                    ssh_clients.append(self._create_ssh_client())
                
                completed_count = 0
                with ThreadPoolExecutor(max_workers=num_connections) as executor:
                    client_cycle = iter(lambda: ssh_clients, None)
                    futures = {}
                    
                    for i, remote_path in enumerate(path_mapping.keys()):
                        ssh_client = ssh_clients[i % num_connections]
                        future = executor.submit(self._get_remote_file_hash_safe, remote_path, ssh_client)
                        futures[future] = remote_path
                    
                    for future in as_completed(futures):
                        if self._cancelled:
                            executor.shutdown(wait=False, cancel_futures=True)
                            self.progress.status = "Cancelled"
                            self._update_progress()
                            return False
                        
                        remote_path, file_hash = future.result()
                        if file_hash:
                            remote_hashes[remote_path] = file_hash
                        
                        # Update progress incrementally
                        completed_count += 1
                        rel_path = path_mapping[futures[future]][1]
                        with self._progress_lock:
                            self.progress.current_file = rel_path
                            self.progress.processed_files += 1
                            self.progress.status = f"Checking remote files: {completed_count}/{len(files)}"
                        self._update_progress()
            finally:
                # Close additional SSH connections
                for ssh in ssh_clients:
                    try:
                        ssh.close()
                    except:
                        pass
            
            # Determine which files to upload
            files_to_upload = []
            for local_path, rel_path in files:
                remote_path = os.path.join(
                    self.project.remote_folder,
                    rel_path
                ).replace('\\', '/')
                
                local_hash = local_hashes.get(local_path)
                remote_hash = remote_hashes.get(remote_path)
                
                if local_hash != remote_hash:
                    files_to_upload.append((local_path, rel_path, remote_path))
                else:
                    with self._progress_lock:
                        self.progress.skipped_files += 1
                        self.progress.processed_files += 1
                        self.progress.current_file = rel_path
                        self.progress.status = f"Up-to-date: {rel_path}"
                    self._update_progress()
            
            # Upload files
            for idx, (local_path, rel_path, remote_path) in enumerate(files_to_upload, 1):
                if self._cancelled:
                    self.progress.status = "Cancelled"
                    self._update_progress()
                    return False
                
                with self._progress_lock:
                    self.progress.current_file = rel_path
                    self.progress.status = f"Uploading: {rel_path} ({idx}/{len(files_to_upload)})"
                self._update_progress()
                
                # Create directory if needed
                remote_dir = os.path.dirname(remote_path)
                self._ensure_remote_dir(remote_dir)
                
                try:
                    self.sftp_client.put(local_path, remote_path)
                    with self._progress_lock:
                        self.progress.uploaded_files += 1
                        self.progress.processed_files += 1
                except Exception as e:
                    self.progress.errors.append(f"Upload error {rel_path}: {str(e)}")
                    with self._progress_lock:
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

