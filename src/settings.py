"""Persistent settings and Windows integration helpers (Auto-start & System Theme)."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from .models import AppSettings

APP_NAME = "AirPodsMonitor"


def get_config_dir() -> Path:
    """Return platform-appropriate configuration directory."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / APP_NAME
    return Path.home() / ".config" / "airpods-monitor"


def get_config_path() -> Path:
    return get_config_dir() / "config.json"


def load_settings() -> AppSettings:
    """Load settings from disk, falling back to defaults."""
    path = get_config_path()
    if not path.exists():
        return AppSettings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        defaults = asdict(AppSettings())
        defaults.update({k: v for k, v in raw.items() if k in defaults})
        return AppSettings(**defaults)
    except Exception:
        return AppSettings()


def save_settings(settings: AppSettings) -> None:
    """Persist settings to disk and sync Windows auto-start registry key."""
    path = get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    set_windows_autostart(settings.start_with_windows)


def is_windows_dark_mode() -> bool:
    """Detect whether Windows 10/11 is currently using Dark Mode for apps."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
    except Exception:
        return False


def resolve_is_dark_theme(theme_setting: str) -> bool:
    """Resolve 'light' | 'dark' | 'system' into a concrete boolean."""
    if theme_setting == "dark":
        return True
    if theme_setting == "light":
        return False
    return is_windows_dark_mode()


def _get_autostart_command() -> str:
    """Build the command string used for Windows Run registry entry."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    # Running from source: prefer pythonw.exe so no console window flashes on startup
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    runner = str(pythonw) if pythonw.exists() else str(exe)
    project_root = Path(__file__).resolve().parent.parent
    return f'"{runner}" -m src.main' if (project_root / "src" / "main.py").exists() else f'"{runner}" "{sys.argv[0]}"'


def set_windows_autostart(enabled: bool) -> bool:
    """Enable or disable starting AirPods Monitor with Windows via HKCU Run key."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        run_key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            run_key_path,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _get_autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
