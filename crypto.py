"""
Password encryption module using AES-256.
Passwords are encrypted with user's master password.
"""

import os
import base64
import hashlib
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pathlib import Path


class PasswordManager:
    """Manager for password encryption/decryption."""
    
    # File with salt for key generation
    SALT_FILE = "Projects/.salt"
    
    def __init__(self):
        self._fernet: Optional[Fernet] = None
        self._master_password: Optional[str] = None
        self._salt: bytes = self._load_or_create_salt()
    
    def _load_or_create_salt(self) -> bytes:
        """Load or create salt for encryption."""
        salt_path = Path(self.SALT_FILE)
        
        if salt_path.exists():
            return salt_path.read_bytes()
        else:
            # Create new salt
            salt = os.urandom(16)
            salt_path.parent.mkdir(exist_ok=True)
            salt_path.write_bytes(salt)
            return salt
    
    def _derive_key(self, password: str) -> bytes:
        """Generate encryption key from master password."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self._salt,
            iterations=480000,  # Recommended number of iterations
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def set_master_password(self, password: str) -> bool:
        """
        Set master password for current session.
        Returns True if password is correct (or this is first run).
        """
        self._master_password = password
        key = self._derive_key(password)
        self._fernet = Fernet(key)
        
        # Check if there's already encrypted data
        # If yes, try to decrypt test string
        test_file = Path("Projects/.test")
        
        if test_file.exists():
            try:
                encrypted_data = test_file.read_bytes()
                decrypted = self._fernet.decrypt(encrypted_data)
                return decrypted == b"password_test"
            except InvalidToken:
                self._fernet = None
                self._master_password = None
                return False
        else:
            # First run - save test string
            encrypted = self._fernet.encrypt(b"password_test")
            test_file.parent.mkdir(exist_ok=True)
            test_file.write_bytes(encrypted)
            return True
    
    def is_unlocked(self) -> bool:
        """Check if password manager is unlocked."""
        return self._fernet is not None
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt string.
        Returns base64-encoded encrypted string with 'enc:' prefix.
        """
        if not self._fernet:
            raise RuntimeError("Password manager is locked. Set master password first.")
        
        if not plaintext:
            return ""
        
        encrypted = self._fernet.encrypt(plaintext.encode())
        return "enc:" + base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt string.
        If string is not encrypted (no 'enc:' prefix), returns as is.
        """
        if not encrypted:
            return ""
        
        # If no encryption prefix, return as is (backward compatibility)
        if not encrypted.startswith("enc:"):
            return encrypted
        
        if not self._fernet:
            raise RuntimeError("Password manager is locked. Set master password first.")
        
        try:
            encrypted_data = base64.urlsafe_b64decode(encrypted[4:])
            decrypted = self._fernet.decrypt(encrypted_data)
            return decrypted.decode()
        except (InvalidToken, Exception) as e:
            raise RuntimeError(f"Failed to decrypt password: {e}")
    
    def is_encrypted(self, value: str) -> bool:
        """Check if string is encrypted."""
        return value.startswith("enc:") if value else False
    
    def change_master_password(self, old_password: str, new_password: str, 
                                get_all_passwords_callback) -> bool:
        """
        Change master password.
        Requires callback function to get all current passwords.
        """
        # Check old password
        if not self.set_master_password(old_password):
            return False
        
        # Get all current passwords in decrypted form
        passwords = get_all_passwords_callback()
        
        # Create new salt
        new_salt = os.urandom(16)
        Path(self.SALT_FILE).write_bytes(new_salt)
        self._salt = new_salt
        
        # Delete test file
        test_file = Path("Projects/.test")
        if test_file.exists():
            test_file.unlink()
        
        # Set new password
        self.set_master_password(new_password)
        
        return True
    
    def reset(self):
        """Reset encryption (delete salt and test file)."""
        salt_path = Path(self.SALT_FILE)
        test_path = Path("Projects/.test")
        
        if salt_path.exists():
            salt_path.unlink()
        if test_path.exists():
            test_path.unlink()
        
        self._salt = self._load_or_create_salt()
        self._fernet = None
        self._master_password = None


# Global password manager instance
password_manager = PasswordManager()

