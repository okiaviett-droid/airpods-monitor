"""Application entry point for AirPods Monitor on Windows."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Optional

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QSystemTrayIcon

from .models import AirPodsStatus, AppSettings
from .scanner import AirPodsScanner
from .settings import load_settings, save_settings
from .ui.popup import AirPodsPopup
from .ui.settings_dialog import SettingsDialog
from .ui.tray import AirPodsTrayIcon

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class AirPodsMonitorApp:
    """Main controller connecting BLE scanner, floating popup, and system tray."""

    def __init__(self, demo_variant: Optional[str] = None) -> None:
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("AirPods Monitor")
        self.app.setQuitOnLastWindowClosed(False)

        self.settings: AppSettings = load_settings()
        self.popup = AirPodsPopup(self.settings)
        self.tray = AirPodsTrayIcon()
        self.scanner = AirPodsScanner(self.settings)

        self._low_battery_notified = False
        self._last_error_notified = ""
        self._demo_variant = demo_variant

        self._connect_signals()

    def _connect_signals(self) -> None:
        self.scanner.device_updated.connect(self._on_device_updated)
        self.scanner.device_connected.connect(self._on_device_connected)
        self.scanner.device_disconnected.connect(self._on_device_disconnected)
        self.scanner.scanner_error.connect(self._on_scanner_error)

        self.tray.show_popup_requested.connect(self._on_show_popup_requested)
        self.tray.settings_requested.connect(self._on_open_settings)
        self.tray.demo_requested.connect(self._on_trigger_demo)
        self.tray.quit_requested.connect(self.quit)

        self.app.aboutToQuit.connect(self.scanner.stop)

    def _on_device_updated(self, status: AirPodsStatus) -> None:
        self.tray.update_status(status)
        if self.popup.isVisible():
            self.popup.update_status(status)
        self._check_low_battery(status)

    def _on_device_connected(self, status: AirPodsStatus) -> None:
        self.tray.update_status(status)
        self.popup.show_popup(status)

    def _on_device_disconnected(self, _address: str) -> None:
        self._low_battery_notified = False
        self.tray.update_status(None)
        if self.popup.isVisible():
            self.popup.animate_hide()

    def _on_scanner_error(self, message: str) -> None:
        if message != self._last_error_notified:
            self._last_error_notified = message
            self.tray.show_notification("AirPods Monitor", message)

    def _on_show_popup_requested(self) -> None:
        if self.popup.isVisible():
            self.popup.animate_hide()
            return
        status = self.scanner.active_status
        if status is not None:
            self.popup.show_popup(status)
        else:
            self.tray.show_notification(
                "Chưa thấy AirPods",
                "Hãy mở nắp hộp AirPods gần máy tính hoặc chọn 'Xem thử giao diện (Demo)' trong menu khay hệ thống.",
            )

    def _on_open_settings(self) -> None:
        dialog = SettingsDialog(self.settings)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings = dialog.get_settings()
            save_settings(self.settings)
            self.scanner.update_settings(self.settings)
            self.popup.update_settings(self.settings)

    def _on_trigger_demo(self, variant: str) -> None:
        self.scanner.trigger_demo(variant)

    def _check_low_battery(self, status: AirPodsStatus) -> None:
        threshold = self.settings.low_battery_alert
        if threshold <= 0:
            return
        lowest = status.lowest_bud_battery()
        if lowest is None:
            return

        if lowest <= threshold and not self._low_battery_notified:
            # Don't alert if the low bud is already charging
            buds = [status.primary_battery] if status.is_single_battery else [status.left, status.right]
            unplugged_low = any(
                b.is_available and b.level is not None and b.level <= threshold and not b.charging
                for b in buds
            )
            if unplugged_low:
                self._low_battery_notified = True
                self.tray.show_notification(
                    f"{status.display_name} sắp hết pin",
                    f"Pin hiện tại còn {lowest}%. Hãy đặt tai nghe vào hộp sạc.",
                )
        elif lowest >= threshold + 10:
            self._low_battery_notified = False

    def run(self) -> int:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        else:
            logger.warning("System tray is not available on this desktop environment.")

        self.scanner.start()

        if self._demo_variant:
            QTimer.singleShot(350, lambda: self.scanner.trigger_demo(self._demo_variant or "pro2"))

        return self.app.exec()

    def quit(self) -> None:
        self.scanner.stop()
        self.tray.hide()
        self.app.quit()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AirPods Monitor — Hiển thị thông tin AirPods và phần trăm pin trên Windows."
    )
    parser.add_argument(
        "--demo",
        nargs="?",
        const="pro2",
        choices=["pro2", "airpods4", "max"],
        help="Chạy kèm giao diện xem thử (pro2, airpods4, max) ngay khi mở ứng dụng.",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args(sys.argv[1:])
    controller = AirPodsMonitorApp(demo_variant=args.demo)
    return controller.run()


if __name__ == "__main__":
    raise SystemExit(main())
