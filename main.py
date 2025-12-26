#!/usr/bin/env python3
"""
Server Synchronizer - CI/CD tool for file synchronization with servers.

Allows uploading project files to a remote server via SFTP
and executing commands via SSH after synchronization.
"""

import sys
import os
import warnings

# Suppress TripleDES warnings from paramiko
warnings.filterwarnings("ignore", message=".*TripleDES.*")

# Add current directory to module search path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main_window import run_app

if __name__ == "__main__":
    run_app()

