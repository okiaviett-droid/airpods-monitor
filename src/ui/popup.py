"""iOS-style floating popup card showing AirPods info and live battery levels."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
)
from PySide6.QtGui import QColor, QFont, QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..models import AirPodsStatus, AppSettings, BatteryReading, FormFactor
from ..settings import resolve_is_dark_theme
from .icons import BatteryBarWidget, DeviceGraphicWidget


class BatterySlotWidget(QWidget):
    """Single column displaying one device component (Left, Right, Case, or Max)."""

    def __init__(self, kind: str, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._kind = kind

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.graphic = DeviceGraphicWidget(kind=kind)
        if kind == "max":
            self.graphic.setFixedSize(112, 86)

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))

        self.battery_bar = BatteryBarWidget()

        self.percent_label = QLabel("--")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percent_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))

        self.badge_label = QLabel("")
        self.badge_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge_label.setFont(QFont("Segoe UI", 8))
        self.badge_label.setFixedHeight(16)

        layout.addWidget(self.graphic, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)
        layout.addWidget(self.battery_bar, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.percent_label)
        layout.addWidget(self.badge_label)

    def update_reading(
        self,
        reading: BatteryReading,
        form_factor: FormFactor,
        is_dark: bool,
        in_ear: bool = False,
    ) -> None:
        self.graphic.set_state(
            form_factor=form_factor,
            dimmed=not reading.is_available,
            charging=reading.charging,
        )
        self.battery_bar.set_battery(reading.level, reading.charging, is_dark)

        if reading.is_available:
            suffix = " ⚡" if reading.charging else ""
            self.percent_label.setText(f"{reading.level}%{suffix}")
        else:
            self.percent_label.setText("--")

        # Secondary status badge
        if reading.charging:
            self.badge_label.setText("Đang sạc")
            self.badge_label.setStyleSheet("color: #30D158; font-weight: 600;")
        elif in_ear:
            self.badge_label.setText("Đang đeo")
            self.badge_label.setStyleSheet("color: #0A84FF; font-weight: 600;")
        elif not reading.is_available:
            self.badge_label.setText("Không kết nối")
            self.badge_label.setStyleSheet("color: #8E8E93;")
        else:
            self.badge_label.setText("")

        text_primary = "#FFFFFF" if is_dark else "#1C1C1E"
        text_secondary = "#AEAEB2" if is_dark else "#636366"
        self.title_label.setStyleSheet(f"color: {text_secondary};")
        self.percent_label.setStyleSheet(f"color: {text_primary};")


class AirPodsPopup(QWidget):
    """Frameless floating iOS-style AirPods battery card."""

    def __init__(self, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._is_dark = resolve_is_dark_theme(settings.theme)
        self._current_status: Optional[AirPodsStatus] = None
        self._anim_group: Optional[QParallelAnimationGroup] = None
        self._is_hovered = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(364, 254)

        self._auto_hide_timer = QTimer(self)
        self._auto_hide_timer.setSingleShot(True)
        self._auto_hide_timer.timeout.connect(self.animate_hide)

        self._build_ui()
        self._apply_theme()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)

        self.card = QFrame(self)
        self.card.setObjectName("popupCard")

        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 95))
        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(20, 16, 20, 16)
        card_layout.setSpacing(10)

        # Header row: Model name + close button
        header = QHBoxLayout()
        header.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        self.model_label = QLabel("AirPods")
        self.model_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))

        self.subtitle_label = QLabel("Đang chờ kết nối Bluetooth...")
        self.subtitle_label.setFont(QFont("Segoe UI", 9))

        title_col.addWidget(self.model_label)
        title_col.addWidget(self.subtitle_label)

        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(self.animate_hide)

        header.addLayout(title_col, 1)
        header.addWidget(self.close_btn, alignment=Qt.AlignmentFlag.AlignTop)
        card_layout.addLayout(header)

        # Earbuds 3-slot container (Left, Right, Case)
        self.earbuds_container = QWidget()
        earbuds_row = QHBoxLayout(self.earbuds_container)
        earbuds_row.setContentsMargins(0, 2, 0, 0)
        earbuds_row.setSpacing(8)

        self.left_slot = BatterySlotWidget("left", "Trái (L)")
        self.right_slot = BatterySlotWidget("right", "Phải (R)")
        self.case_slot = BatterySlotWidget("case", "Hộp sạc")

        earbuds_row.addWidget(self.left_slot, 1)
        earbuds_row.addWidget(self.right_slot, 1)
        earbuds_row.addWidget(self.case_slot, 1)

        # Single-battery container (AirPods Max / Over-ear Beats)
        self.single_container = QWidget()
        single_row = QHBoxLayout(self.single_container)
        single_row.setContentsMargins(0, 2, 0, 0)
        self.single_slot = BatterySlotWidget("max", "Pin tai nghe")
        single_row.addWidget(self.single_slot, alignment=Qt.AlignmentFlag.AlignCenter)
        self.single_container.hide()

        card_layout.addWidget(self.earbuds_container, 1)
        card_layout.addWidget(self.single_container, 1)

        outer.addWidget(self.card)

    def update_settings(self, settings: AppSettings) -> None:
        self._settings = settings
        self._is_dark = resolve_is_dark_theme(settings.theme)
        self._apply_theme()
        if self._current_status is not None:
            self.update_status(self._current_status)

    def _apply_theme(self) -> None:
        if self._is_dark:
            card_bg = "rgba(28, 28, 30, 248)"
            border = "1px solid rgba(255, 255, 255, 0.12)"
            title_color = "#FFFFFF"
            sub_color = "#98989D"
            btn_bg = "rgba(255, 255, 255, 0.10)"
            btn_hover = "rgba(255, 255, 255, 0.20)"
            btn_fg = "#E5E5EA"
        else:
            card_bg = "rgba(252, 252, 254, 250)"
            border = "1px solid rgba(0, 0, 0, 0.08)"
            title_color = "#1C1C1E"
            sub_color = "#6E6E73"
            btn_bg = "rgba(0, 0, 0, 0.06)"
            btn_hover = "rgba(0, 0, 0, 0.12)"
            btn_fg = "#3A3A3C"

        self.card.setStyleSheet(
            f"""
            QFrame#popupCard {{
                background-color: {card_bg};
                border: {border};
                border-radius: 22px;
            }}
            """
        )
        self.model_label.setStyleSheet(f"color: {title_color}; background: transparent;")
        self.subtitle_label.setStyleSheet(f"color: {sub_color}; background: transparent;")
        self.close_btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {btn_bg};
                color: {btn_fg};
                border: none;
                border-radius: 14px;
                font-size: 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {btn_hover};
            }}
            """
        )

    def update_status(self, status: AirPodsStatus) -> None:
        self._current_status = status
        self._is_dark = resolve_is_dark_theme(self._settings.theme)
        self._apply_theme()

        self.model_label.setText(status.display_name)

        state_parts = ["Đã kết nối"]
        if status.lid_open and not status.is_single_battery:
            state_parts.append("Đang mở nắp")
        state_parts.append(f"Tín hiệu {status.rssi} dBm")
        self.subtitle_label.setText(" • ".join(state_parts))

        if status.is_single_battery:
            self.earbuds_container.hide()
            self.single_container.show()
            self.single_slot.update_reading(
                status.primary_battery,
                status.model.form_factor,
                self._is_dark,
                in_ear=status.left_in_ear or status.right_in_ear,
            )
        else:
            self.single_container.hide()
            self.earbuds_container.show()
            self.left_slot.update_reading(
                status.left,
                status.model.form_factor,
                self._is_dark,
                in_ear=status.left_in_ear,
            )
            self.right_slot.update_reading(
                status.right,
                status.model.form_factor,
                self._is_dark,
                in_ear=status.right_in_ear,
            )
            self.case_slot.update_reading(
                status.case,
                status.model.form_factor,
                self._is_dark,
                in_ear=False,
            )

    def _target_position(self) -> QPoint:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return QPoint(100, 100)
        geom = screen.availableGeometry()
        margin = 16
        pos = self._settings.popup_position

        if pos == "bottom_center":
            x = geom.x() + (geom.width() - self.width()) // 2
            y = geom.y() + geom.height() - self.height() - margin
        elif pos == "top_right":
            x = geom.x() + geom.width() - self.width() - margin
            y = geom.y() + margin
        else:  # bottom_right
            x = geom.x() + geom.width() - self.width() - margin
            y = geom.y() + geom.height() - self.height() - margin
        return QPoint(x, y)

    def show_popup(self, status: Optional[AirPodsStatus] = None) -> None:
        """Display the popup with a smooth iOS-style slide-up and fade-in animation."""
        if status is not None:
            self.update_status(status)

        target = self._target_position()
        start = QPoint(target.x(), target.y() + 26)

        if self._anim_group is not None:
            self._anim_group.stop()

        if not self.isVisible():
            self.move(start)
            self.setWindowOpacity(0.0)
            self.show()

            pos_anim = QPropertyAnimation(self, b"pos", self)
            pos_anim.setDuration(260)
            pos_anim.setStartValue(start)
            pos_anim.setEndValue(target)
            pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

            fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
            fade_anim.setDuration(220)
            fade_anim.setStartValue(0.0)
            fade_anim.setEndValue(1.0)
            fade_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

            group = QParallelAnimationGroup(self)
            group.addAnimation(pos_anim)
            group.addAnimation(fade_anim)
            self._anim_group = group
            group.start()
        else:
            self.move(target)
            self.setWindowOpacity(1.0)
            self.raise_()

        self._restart_auto_hide()

    def _restart_auto_hide(self) -> None:
        self._auto_hide_timer.stop()
        delay = self._settings.auto_hide_seconds
        if delay > 0 and not self._is_hovered:
            self._auto_hide_timer.start(delay * 1000)

    def animate_hide(self) -> None:
        self._auto_hide_timer.stop()
        if not self.isVisible():
            return

        if self._anim_group is not None:
            self._anim_group.stop()

        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(180)
        fade.setStartValue(self.windowOpacity())
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.InQuad)

        group = QParallelAnimationGroup(self)
        group.addAnimation(fade)
        group.finished.connect(self.hide)
        self._anim_group = group
        group.start()

    def enterEvent(self, event) -> None:
        self._is_hovered = True
        self._auto_hide_timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._is_hovered = False
        self._restart_auto_hide()
        super().leaveEvent(event)
