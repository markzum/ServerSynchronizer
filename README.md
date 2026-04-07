# Server Synchronizer ⚡

Tool for synchronizing project files with remote server via SFTP.
Perfect for CI/CD and fast web application deployment.

## Features

- 📁 **File Synchronization** — upload local files to remote server via SFTP
- 🔄 **Smart Sync** — only modified files are transferred (MD5 hash comparison)
- 🚫 **Exclusion System** — supports patterns like `.gitignore`
- ⚡ **Command Execution** — automatic SSH command execution after synchronization
- 📊 **Progress Bar** — real-time upload progress tracking
- 📂 **Project Grouping** — organize projects into folders/groups
- 💾 **YAML Configuration** — each project saved in separate `.yaml` file
- 🔐 **Password Encryption** — all server passwords encrypted with AES-256
- 🔑 **SSH Key Authentication** — connect via private key file instead of password

## Installation

```bash
pip install -r requirements.txt
```

## Running

```bash
python main.py
```

## Usage

### Master Password

On first launch, you'll be prompted to create a master password. This password encrypts all server credentials using AES-256.

**Important:** Remember your master password! Without it, you won't be able to access saved credentials.

### Adding a Project

1. Click "⚙️ Project Manager"
2. Click "➕ Add"
3. Fill in project details:
   - Project name
   - Local folder (where to copy from)
   - Remote folder (where to copy to)
    - Server credentials (host, port, login, password or private key path)
   - Post-sync command (optional)
   - Exclusions (optional)

### Synchronization

1. Select project from list
2. Click "🔄 Deploy" or double-click project
3. Monitor progress in bottom section

## Project File Format (YAML)

```yaml
id: abc12345
name: My Project
local_folder: C:\Projects\MyApp
remote_folder: /var/www/myapp
exclude_patterns:
  - .git/
  - node_modules/
  - "*.log"
  - __pycache__/
post_sync_command: sudo systemctl restart nginx
server:
  host: example.com
  port: 22
  username: root
  auth_method: private_key  # password | private_key
  password: ''
  private_key_path: C:\\Users\\user\\.ssh\\id_ed25519
group: Websites
order: 0
```

## Exclusion Patterns

Supports patterns in `.gitignore` format:

- `*.log` — all files with `.log` extension
- `node_modules/` — `node_modules` folder
- `.git/` — `.git` folder
- `**/*.pyc` — all `.pyc` files in all folders
- `!important.log` — exception to rules (this file will be synced)

## File Structure

```
ServerSynchronizer/
├── main.py                    # Entry point
├── main_window.py             # Main application window
├── project_editor.py          # Project editing dialogs
├── project_manager.py         # YAML project file management
├── sync_engine.py             # Synchronization engine (SFTP/SSH)
├── crypto.py                  # Password encryption (AES-256)
├── master_password_dialog.py  # Master password dialog
├── styles.py                  # Modern High-Tech styles
├── requirements.txt           # Dependencies
└── Projects/                  # Project configuration folder
    ├── .salt                  # Encryption salt
    ├── .test                  # Password verification file
    ├── project1.yaml
    └── project2.yaml
```

## Requirements

- Python 3.10+
- PyQt6
- paramiko (for SFTP/SSH)
- PyYAML
- pathspec (for exclusion pattern processing)
- qtawesome (for Font Awesome icons)
- cryptography (for AES-256 encryption)

## Security

### Password Encryption

- **Algorithm:** AES-256 (Fernet)
- **Key Derivation:** PBKDF2-HMAC-SHA256 with 480,000 iterations
- **Salt:** Unique 16-byte salt per installation
- **Storage:** Encrypted passwords stored with `enc:` prefix in YAML

⚠️ **Security Note:** The master password is required each time you start the application. Without it, you cannot access encrypted credentials.

### Project Management

- Each project has unique ID
- Projects can be organized in groups
- Drag & drop support for reordering
- Passwords automatically encrypted on save
- Backward compatible with unencrypted passwords

## License

MIT
