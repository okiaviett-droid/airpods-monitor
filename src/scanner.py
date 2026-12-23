"""Background BLE scanner using bleak to detect nearby AirPods advertisements."""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from datetime import datetime
from typing import Dict, Optional

from PySide6.QtCore import QObject, Signal

from .models import AirPodsModelInfo, AirPodsStatus, AppSettings, BatteryReading, FormFactor
from .parser import APPLE_COMPANY_ID, parse_apple_manufacturer_data

logger = logging.getLogger(__name__)

# Seconds without a BLE packet before considering the AirPods disconnected
DISCONNECT_TIMEOUT_SECONDS = 35.0
# Minimum cooldown between automatic popups for the same device
POPUP_COOLDOWN_SECONDS = 12.0


class AirPodsScanner(QObject):
    """Runs an async bleak BLE scanner in a background thread and emits Qt signals."""

    device_updated = Signal(object)       # AirPodsStatus
    device_connected = Signal(object)     # AirPodsStatus (initial connect or lid open)
    device_disconnected = Signal(str)     # address
    scanner_error = Signal(str)           # human-readable Vietnamese error
    scanner_state_changed = Signal(bool)  # True = scanning, False = stopped

    def __init__(self, settings: AppSettings, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._devices: Dict[str, AirPodsStatus] = {}
        self._active_address: Optional[str] = None
        self._last_popup_time: float = 0.0
        self._lock = threading.Lock()

    def update_settings(self, settings: AppSettings) -> None:
        with self._lock:
            self._settings = settings

    @property
    def active_status(self) -> Optional[AirPodsStatus]:
        with self._lock:
            if self._active_address and self._active_address in self._devices:
                return self._devices[self._active_address]
            return None

    def start(self) -> None:
        """Start the BLE scanning thread."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="AirPodsBLEScanner",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the BLE scanning thread cleanly."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self.scanner_state_changed.emit(False)

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._scan_forever())
        finally:
            loop.close()

    async def _scan_forever(self) -> None:
        try:
            from bleak import BleakScanner
        except ImportError:
            self.scanner_error.emit(
                "Chưa cài thư viện 'bleak'. Hãy chạy: pip install -r requirements.txt"
            )
            return

        while not self._stop_event.is_set():
            scanner = None
            try:
                scanner = BleakScanner(detection_callback=self._on_advertisement)
                await scanner.start()
                self.scanner_state_changed.emit(True)
                logger.info("BLE scanner started")

                while not self._stop_event.is_set():
                    await asyncio.sleep(1.0)
                    self._check_disconnects()

            except Exception as exc:
                self.scanner_state_changed.emit(False)
                msg = str(exc)
                logger.warning("BLE scanner error: %s", msg)
                if "radio" in msg.lower() or "bluetooth" in msg.lower() or "adapter" in msg.lower():
                    self.scanner_error.emit(
                        "Không thể bật quét Bluetooth. Vui lòng kiểm tra Bluetooth trên Windows đã được bật."
                    )
                else:
                    self.scanner_error.emit(f"Lỗi quét Bluetooth: {msg}")
                # Wait before retrying so we don't spin on a disabled Bluetooth adapter
                for _ in range(5):
                    if self._stop_event.is_set():
                        break
                    await asyncio.sleep(1.0)
            finally:
                if scanner is not None:
                    try:
                        await scanner.stop()
                    except Exception:
                        pass

    def _on_advertisement(self, device, advertisement_data) -> None:
        """Callback invoked by bleak for every BLE advertisement packet."""
        mdata = getattr(advertisement_data, "manufacturer_data", None)
        if not mdata or APPLE_COMPANY_ID not in mdata:
            return

        raw_bytes = bytes(mdata[APPLE_COMPANY_ID])
        rssi = getattr(advertisement_data, "rssi", None)
        if rssi is None:
            rssi = getattr(device, "rssi", -100)
        if rssi is None:
            rssi = -100

        with self._lock:
            threshold = self._settings.rssi_threshold
        if rssi < threshold:
            return

        address = getattr(device, "address", "UNKNOWN")
        status = parse_apple_manufacturer_data(raw_bytes, address=address, rssi=int(rssi))
        if status is None:
            return

        self._handle_parsed_status(status)

    def _handle_parsed_status(self, status: AirPodsStatus) -> None:
        now_monotonic = time.monotonic()
        should_popup = False

        with self._lock:
            prev = self._devices.get(status.address)
            self._devices[status.address] = status

            # Lock onto the strongest/closest AirPods so nearby strangers don't hijack the UI
            if self._active_address is None or self._active_address not in self._devices:
                self._active_address = status.address
            elif self._active_address != status.address:
                active = self._devices[self._active_address]
                if status.rssi > active.rssi + 6:
                    self._active_address = status.address

            if self._active_address != status.address:
                return

            auto_connect = self._settings.auto_popup_on_connect
            auto_lid = self._settings.auto_popup_on_lid_open

            if prev is None:
                # Newly detected AirPods
                should_popup = auto_connect
            else:
                # Lid just opened or lid open counter incremented
                lid_triggered = (
                    (status.lid_open and not prev.lid_open)
                    or (status.lid_open and status.lid_open_count != prev.lid_open_count)
                )
                if lid_triggered and auto_lid:
                    should_popup = True

            if should_popup and (now_monotonic - self._last_popup_time) >= POPUP_COOLDOWN_SECONDS:
                self._last_popup_time = now_monotonic
            else:
                should_popup = False

        self.device_updated.emit(status)
        if should_popup:
            self.device_connected.emit(status)

    def _check_disconnects(self) -> None:
        now = datetime.now()
        disconnected_addr: Optional[str] = None

        with self._lock:
            stale = [
                addr
                for addr, st in self._devices.items()
                if (now - st.last_seen).total_seconds() > DISCONNECT_TIMEOUT_SECONDS
            ]
            for addr in stale:
                self._devices.pop(addr, None)
                if addr == self._active_address:
                    disconnected_addr = addr
                    self._active_address = None

            # Fallback to another seen device if available
            if self._active_address is None and self._devices:
                best = max(self._devices.values(), key=lambda s: s.rssi)
                self._active_address = best.address

        if disconnected_addr:
            self.device_disconnected.emit(disconnected_addr)

    def trigger_demo(self, variant: str = "pro2") -> AirPodsStatus:
        """Emit a realistic simulated AirPods status for testing the UI without hardware."""
        if variant == "max":
            status = AirPodsStatus(
                address="DEMO-AIRPODS-MAX",
                model=AirPodsModelInfo(0x1F20, "AirPods Max (USB-C)", FormFactor.AIRPODS_MAX, single_battery=True),
                left=BatteryReading(level=78, charging=False),
                right=BatteryReading(level=None, charging=False),
                case=BatteryReading(level=None, charging=False),
                left_in_ear=True,
                rssi=-42,
            )
        elif variant == "airpods4":
            status = AirPodsStatus(
                address="DEMO-AIRPODS-4",
                model=AirPodsModelInfo(0x1B20, "AirPods 4 (ANC)", FormFactor.AIRPODS),
                left=BatteryReading(level=100, charging=False),
                right=BatteryReading(level=90, charging=False),
                case=BatteryReading(level=60, charging=True),
                left_in_ear=True,
                right_in_ear=True,
                lid_open=True,
                rssi=-45,
            )
        else:
            status = AirPodsStatus(
                address="DEMO-AIRPODS-PRO2",
                model=AirPodsModelInfo(0x2420, "AirPods Pro 2 (USB-C)", FormFactor.AIRPODS_PRO),
                left=BatteryReading(level=90, charging=False),
                right=BatteryReading(level=85, charging=True),
                case=BatteryReading(level=70, charging=True),
                left_in_ear=True,
                right_in_ear=False,
                lid_open=True,
                rssi=-40,
            )

        with self._lock:
            self._devices[status.address] = status
            self._active_address = status.address

        self.device_updated.emit(status)
        self.device_connected.emit(status)
        return status
