"""Data models for AirPods Monitor."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class FormFactor(str, Enum):
    """Visual form factor of the audio device."""

    AIRPODS = "airpods"          # AirPods 1, 2, 3, 4
    AIRPODS_PRO = "airpods_pro"  # AirPods Pro 1, 2
    AIRPODS_MAX = "airpods_max"  # AirPods Max (single battery)
    BEATS = "beats"              # Beats devices


@dataclass(frozen=True)
class AirPodsModelInfo:
    """Static metadata for a known Apple/Beats model ID."""

    model_id: int
    name: str
    form_factor: FormFactor
    single_battery: bool = False


@dataclass
class BatteryReading:
    """Battery level and charging state for one component (left, right, or case)."""

    level: Optional[int] = None  # 0..100, or None if disconnected/unknown
    charging: bool = False

    @property
    def is_available(self) -> bool:
        return self.level is not None and 0 <= self.level <= 100

    @property
    def display_text(self) -> str:
        if not self.is_available:
            return "--"
        return f"{self.level}%"


@dataclass
class AirPodsStatus:
    """Parsed live status from an Apple Continuity BLE advertisement."""

    address: str
    model: AirPodsModelInfo
    left: BatteryReading = field(default_factory=BatteryReading)
    right: BatteryReading = field(default_factory=BatteryReading)
    case: BatteryReading = field(default_factory=BatteryReading)
    left_in_ear: bool = False
    right_in_ear: bool = False
    lid_open: bool = False
    lid_open_count: int = 0
    color_code: int = 0
    rssi: int = -100
    raw_hex: str = ""
    last_seen: datetime = field(default_factory=datetime.now)

    @property
    def display_name(self) -> str:
        return self.model.name

    @property
    def is_single_battery(self) -> bool:
        return self.model.single_battery

    @property
    def primary_battery(self) -> BatteryReading:
        """Return the main battery for single-battery devices (e.g. AirPods Max)."""
        if self.left.is_available:
            return self.left
        if self.right.is_available:
            return self.right
        return BatteryReading()

    def summary_text(self) -> str:
        """One-line battery summary for system tray tooltip."""
        if self.is_single_battery:
            bat = self.primary_battery
            chg = " ⚡" if bat.charging else ""
            return f"{self.display_name}: {bat.display_text}{chg}"

        parts = []
        if self.left.is_available:
            chg = "⚡" if self.left.charging else ""
            parts.append(f"L: {self.left.level}%{chg}")
        if self.right.is_available:
            chg = "⚡" if self.right.charging else ""
            parts.append(f"R: {self.right.level}%{chg}")
        if self.case.is_available:
            chg = "⚡" if self.case.charging else ""
            parts.append(f"Case: {self.case.level}%{chg}")

        if not parts:
            return f"{self.display_name}: Đang kết nối..."
        return f"{self.display_name} ({' | '.join(parts)})"

    def lowest_bud_battery(self) -> Optional[int]:
        """Return lowest available bud (or headphone) battery percentage for tray badge."""
        if self.is_single_battery:
            return self.primary_battery.level
        levels = [b.level for b in (self.left, self.right) if b.is_available and b.level is not None]
        if levels:
            return min(levels)
        return self.case.level if self.case.is_available else None


@dataclass
class AppSettings:
    """User-configurable application settings."""

    theme: str = "system"             # "light", "dark", "system"
    popup_position: str = "bottom_right"  # "bottom_right", "bottom_center", "top_right"
    auto_hide_seconds: int = 8        # 0 = do not auto-hide
    rssi_threshold: int = -75         # Minimum signal strength in dBm to avoid neighbors' AirPods
    auto_popup_on_connect: bool = True
    auto_popup_on_lid_open: bool = True
    start_with_windows: bool = False
    low_battery_alert: int = 20       # Notify when bud battery <= this % (0 = disabled)
