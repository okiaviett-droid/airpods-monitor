"""Windows System Tray icon and context menu for AirPods Monitor."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from ..models import AirPodsStatus
from .icons import create_tray_icon


class AirPodsTrayIcon(QSystemTrayIcon):
    """System tray icon displaying live AirPods battery and quick actions."""

    show_popup_requested = Signal()
    settings_requested = Signal()
    demo_requested = Signal(str)  # "pro2" | "airpods4" | "max"
    quit_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(create_tray_icon(None, connected=False), parent)
        self.setToolTip("AirPods Monitor — Đang quét Bluetooth...")

        self._menu = QMenu()

        self._status_action = QAction("Chưa kết nối AirPods", self._menu)
        self._status_action.setEnabled(False)
        self._menu.addAction(self._status_action)

        self._menu.addSeparator()

        self._show_action = QAction("Hiện bảng pin AirPods", self._menu)
        self._show_action.triggered.connect(self.show_popup_requested.emit)
        self._menu.addAction(self._show_action)

        # Demo submenu so user can test popup immediately
        demo_menu = self._menu.addMenu("Xem thử giao diện (Demo)")
        act_pro2 = QAction("AirPods Pro 2 (USB-C)", demo_menu)
        act_pro2.triggered.connect(lambda: self.demo_requested.emit("pro2"))
        act_ap4 = QAction("AirPods 4 (ANC)", demo_menu)
        act_ap4.triggered.connect(lambda: self.demo_requested.emit("airpods4"))
        act_max = QAction("AirPods Max (USB-C)", demo_menu)
        act_max.triggered.connect(lambda: self.demo_requested.emit("max"))
        demo_menu.addAction(act_pro2)
        demo_menu.addAction(act_ap4)
        demo_menu.addAction(act_max)

        self._settings_action = QAction("Cài đặt...", self._menu)
        self._settings_action.triggered.connect(self.settings_requested.emit)
        self._menu.addAction(self._settings_action)

        self._menu.addSeparator()

        self._quit_action = QAction("Thoát", self._menu)
        self._quit_action.triggered.connect(self.quit_requested.emit)
        self._menu.addAction(self._quit_action)

        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_popup_requested.emit()

    def update_status(self, status: Optional[AirPodsStatus]) -> None:
        if status is None:
            self.setIcon(create_tray_icon(None, connected=False))
            self.setToolTip("AirPods Monitor — Đang quét Bluetooth...")
            self._status_action.setText("Chưa kết nối AirPods")
            return

        summary = status.summary_text()
        self.setToolTip(summary)
        self._status_action.setText(summary)
        self.setIcon(create_tray_icon(status.lowest_bud_battery(), connected=True))

    def show_notification(self, title: str, message: str) -> None:
        self.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 4000)
