#!/usr/bin/env python3
"""
Cloudflared Tunnel Manager
Installs cloudflared if needed and creates tunnels for local services.
"""

import subprocess
import shutil
import os
import sys
import platform
import urllib.request
import tarfile
import zipfile
import tempfile
from pathlib import Path
from typing import Optional, Tuple


class CloudflaredManager:
    def __init__(self):
        self.cloudflared_path = self._find_cloudflared()
        self.temp_dir = None
        
    def _find_cloudflared(self) -> Optional[str]:
        """Check if cloudflared is already installed."""
        cloudflared = shutil.which('cloudflared')
        if cloudflared:
            return cloudflared
        return None
    
    def _get_platform_info(self) -> Tuple[str, str]:
        """Get platform-specific download info."""
        system = platform.system().lower()
        machine = platform.machine().lower()
        
        if system == 'linux':
            if machine in ['x86_64', 'amd64']:
                return 'linux', 'amd64'
            elif machine in ['aarch64', 'arm64']:
                return 'linux', 'arm64'
        elif system == 'darwin':
            if machine == 'arm64':
                return 'darwin', 'arm64'
            else:
                return 'darwin', 'amd64'
        elif system == 'windows':
            return 'windows', 'amd64'
        
        raise ValueError(f"Unsupported platform: {system} {machine}")
    
    def install_cloudflared(self) -> str:
        """Download and install cloudflared."""
        if self.cloudflared_path:
            print(f"cloudflared already installed at: {self.cloudflared_path}")
            return self.cloudflared_path
        
        print("Installing cloudflared...")
        system, arch = self._get_platform_info()
        
        # Create temp directory for installation
        self.temp_dir = tempfile.mkdtemp()
        
        if system == 'windows':
            url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-{arch}.exe"
            exe_path = os.path.join(self.temp_dir, 'cloudflared.exe')
            urllib.request.urlretrieve(url, exe_path)
            # On Windows, we'll use it from temp or copy to a permanent location
            cloudflared_path = exe_path
        else:
            url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-{system}-{arch}"
            cloudflared_path = os.path.join(self.temp_dir, 'cloudflared')
            urllib.request.urlretrieve(url, cloudflared_path)
            os.chmod(cloudflared_path, 0o755)
        
        self.cloudflared_path = cloudflared_path
        print(f"cloudflared installed to: {cloudflared_path}")
        return cloudflared_path
    
    def create_tunnel(self, host: str = 'localhost', port: int = 8080, 
                     url_only: bool = False) -> Optional[str]:
        """
        Create a cloudflared tunnel.
        
        Args:
            host: Host to tunnel (default: localhost)
            port: Port to tunnel (default: 8080)
            url_only: If True, only return the URL, don't keep process running
        
        Returns:
            The tunnel URL if url_only is True, None otherwise
        """
        if not self.cloudflared_path:
            self.install_cloudflared()
        
        if not self.cloudflared_path:
            raise RuntimeError("Failed to install cloudflared")
        
        print(f"Creating tunnel to {host}:{port}...")
        
        # Build the command
        cmd = [
            self.cloudflared_path,
            'tunnel',
            '--url', f'http://{host}:{port}'
        ]
        
        if url_only:
            # Get the URL and return it
            try:
                result = subprocess.run(
                    cmd + ['--no-autoupdate'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                # Parse the output to extract the URL
                for line in result.stderr.split('\n'):
                    if 'https://' in line and '.trycloudflare.com' in line:
                        url = line.strip().split()[-1] if line.strip().split() else None
                        if url and url.startswith('https://'):
                            return url
                # If parsing fails, try stdout
                for line in result.stdout.split('\n'):
                    if 'https://' in line and '.trycloudflare.com' in line:
                        url = line.strip().split()[-1] if line.strip().split() else None
                        if url and url.startswith('https://'):
                            return url
            except subprocess.TimeoutExpired:
                pass
        
        # Start the tunnel process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        # Wait for the URL to appear
        url = None
        for line in process.stdout:
            print(line, end='')
            if 'https://' in line and '.trycloudflare.com' in line:
                # Extract URL from the line
                parts = line.split()
                for part in parts:
                    if part.startswith('https://') and '.trycloudflare.com' in part:
                        url = part.strip()
                        break
                if url:
                    break
        
        if url:
            print(f"\n✓ Tunnel created successfully!")
            print(f"  Public URL: {url}")
            print(f"  Local: http://{host}:{port}")
            print(f"\nPress Ctrl+C to stop the tunnel...")
            return process, url
        else:
            print("Warning: Could not extract tunnel URL from output")
            return process, None
    
    def run_tunnel_blocking(self, host: str = 'localhost', port: int = 8080):
        """Run tunnel and block until interrupted."""
        result = self.create_tunnel(host, port)
        if result:
            process, url = result
            try:
                # Keep reading output
                for line in process.stdout:
                    print(line, end='')
            except KeyboardInterrupt:
                print("\n\nStopping tunnel...")
                process.terminate()
                process.wait()
                print("Tunnel stopped.")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Install and use cloudflared to tunnel local services'
    )
    parser.add_argument(
        '--host',
        default='localhost',
        help='Host to tunnel (default: localhost)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=8080,
        help='Port to tunnel (default: 8080)'
    )
    parser.add_argument(
        '--install-only',
        action='store_true',
        help='Only install cloudflared, do not create tunnel'
    )
    parser.add_argument(
        '--url-only',
        action='store_true',
        help='Get tunnel URL and exit (non-blocking)'
    )
    
    args = parser.parse_args()
    
    manager = CloudflaredManager()
    
    if args.install_only:
        manager.install_cloudflared()
        print("Installation complete!")
        return
    
    if args.url_only:
        manager.install_cloudflared()
        url = manager.create_tunnel(args.host, args.port, url_only=True)
        if url:
            print(url)
        return
    
    # Run tunnel blocking
    manager.install_cloudflared()
    manager.run_tunnel_blocking(args.host, args.port)


if __name__ == '__main__':
    main()

