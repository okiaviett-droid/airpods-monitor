"""Custom vector drawings (AirPods, Case, AirPods Max, Battery Pill, System Tray Icon)."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from ..models import FormFactor


def draw_earbud(
    painter: QPainter,
    rect: QRectF,
    side: str = "left",
    is_pro: bool = False,
    dimmed: bool = False,
) -> None:
    """Draw a clean vector AirPod or AirPods Pro earbud."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if dimmed:
        painter.setOpacity(0.35)

    cx = rect.center().x()
    cy = rect.center().y()
    scale = min(rect.width(), rect.height()) / 64.0
    painter.translate(cx, cy)
    if side == "right":
        painter.scale(-scale, scale)
    else:
        painter.scale(scale, scale)

    # Subtle metallic-white body gradient
    body_grad = QLinearGradient(-16, -24, 16, 24)
    body_grad.setColorAt(0.0, QColor("#FFFFFF"))
    body_grad.setColorAt(0.6, QColor("#F0F2F5"))
    body_grad.setColorAt(1.0, QColor("#D8DCE3"))

    outline = QPen(QColor("#C4C9D4"), 1.3)
    painter.setPen(outline)
    painter.setBrush(QBrush(body_grad))

    if is_pro:
        # Silicone ear tip
        tip_grad = QLinearGradient(-20, -16, -8, -4)
        tip_grad.setColorAt(0.0, QColor("#F5F6FA"))
        tip_grad.setColorAt(1.0, QColor("#DFE3EC"))
        painter.setBrush(QBrush(tip_grad))
        painter.drawEllipse(QRectF(-21, -17, 13, 15))

        # Rounded Pro head
        painter.setBrush(QBrush(body_grad))
        painter.drawRoundedRect(QRectF(-13, -19, 22, 19), 9.5, 9.5)

        # Short angled stem
        stem = QPainterPath()
        stem.addRoundedRect(QRectF(1, -5, 7.5, 25), 3.7, 3.7)
        painter.drawPath(stem)

        # Black acoustic vent mesh
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2C2C2E"))
        painter.drawRoundedRect(QRectF(-4, -14, 7, 3.2), 1.5, 1.5)

        # Silver charging contact at stem tip
        painter.setBrush(QColor("#AEAEB2"))
        painter.drawRoundedRect(QRectF(2.2, 17, 5.1, 2.8), 1.2, 1.2)
    else:
        # Classic AirPods head
        painter.drawEllipse(QRectF(-16, -20, 22, 18))

        # Longer slender stem
        painter.drawRoundedRect(QRectF(-1, -6, 6.8, 29), 3.4, 3.4)

        # Speaker grille
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2C2C2E"))
        painter.drawEllipse(QRectF(-12, -14, 4.5, 6.5))

        # Metallic ring at bottom of stem
        painter.setBrush(QColor("#AEAEB2"))
        painter.drawRoundedRect(QRectF(0.1, 20, 4.6, 2.8), 1.2, 1.2)

    painter.restore()


def draw_charging_case(
    painter: QPainter,
    rect: QRectF,
    is_pro: bool = False,
    led_charging: bool = False,
    dimmed: bool = False,
) -> None:
    """Draw a clean vector AirPods charging case."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if dimmed:
        painter.setOpacity(0.35)

    cx = rect.center().x()
    cy = rect.center().y()
    scale = min(rect.width(), rect.height()) / 64.0
    painter.translate(cx, cy)
    painter.scale(scale, scale)

    w = 48.0 if is_pro else 40.0
    h = 38.0 if is_pro else 44.0
    rx = -w / 2.0
    ry = -h / 2.0

    case_grad = QLinearGradient(rx, ry, rx + w, ry + h)
    case_grad.setColorAt(0.0, QColor("#FFFFFF"))
    case_grad.setColorAt(0.65, QColor("#EFF1F5"))
    case_grad.setColorAt(1.0, QColor("#D5DAE2"))

    painter.setPen(QPen(QColor("#C0C6D0"), 1.4))
    painter.setBrush(QBrush(case_grad))
    painter.drawRoundedRect(QRectF(rx, ry, w, h), 11, 11)

    # Lid seam line
    seam_y = ry + h * 0.34
    painter.setPen(QPen(QColor("#C8CDD6"), 1.1))
    painter.drawLine(QPointF(rx + 1.5, seam_y), QPointF(rx + w - 1.5, seam_y))

    # Subtle notch indent
    painter.setBrush(QColor("#D0D5DE"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(QRectF(-6, seam_y - 1.2, 12, 2.4), 1.2, 1.2)

    # Status LED dot (amber when charging, green when ready)
    led_color = QColor("#FF9F0A") if led_charging else QColor("#30D158")
    painter.setBrush(led_color)
    painter.drawEllipse(QPointF(0, seam_y + 9), 2.3, 2.3)

    painter.restore()


def draw_airpods_max(
    painter: QPainter,
    rect: QRectF,
    dimmed: bool = False,
) -> None:
    """Draw a clean vector AirPods Max illustration."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if dimmed:
        painter.setOpacity(0.35)

    cx = rect.center().x()
    cy = rect.center().y()
    scale = min(rect.width(), rect.height()) / 80.0
    painter.translate(cx, cy)
    painter.scale(scale, scale)

    # Canopy headband arch
    arch = QPainterPath()
    arch.moveTo(-26, 2)
    arch.cubicTo(-26, -34, 26, -34, 26, 2)
    painter.setPen(QPen(QColor("#C7CCD6"), 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(arch)

    # Inner mesh highlight
    painter.setPen(QPen(QColor("#E8EBF0"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(arch)

    # Ear cups
    cup_grad = QLinearGradient(-32, -2, -16, 28)
    cup_grad.setColorAt(0.0, QColor("#F5F7FA"))
    cup_grad.setColorAt(1.0, QColor("#CFD5DF"))
    painter.setPen(QPen(QColor("#B0B7C3"), 1.3))
    painter.setBrush(QBrush(cup_grad))

    painter.drawRoundedRect(QRectF(-33, -2, 15, 28), 7, 7)
    painter.drawRoundedRect(QRectF(18, -2, 15, 28), 7, 7)

    # Inner ear cushions
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#545862"))
    painter.drawRoundedRect(QRectF(-21, 1, 5, 22), 2.5, 2.5)
    painter.drawRoundedRect(QRectF(16, 1, 5, 22), 2.5, 2.5)

    painter.restore()


class DeviceGraphicWidget(QWidget):
    """Widget displaying a single AirPod, Case, or AirPods Max vector graphic."""

    def __init__(
        self,
        kind: str,  # "left", "right", "case", "max"
        form_factor: FormFactor = FormFactor.AIRPODS_PRO,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._kind = kind
        self._form_factor = form_factor
        self._dimmed = False
        self._charging = False
        self.setFixedSize(76, 68)

    def set_state(
        self,
        form_factor: FormFactor,
        dimmed: bool = False,
        charging: bool = False,
    ) -> None:
        self._form_factor = form_factor
        self._dimmed = dimmed
        self._charging = charging
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        rect = QRectF(4, 4, self.width() - 8, self.height() - 8)
        is_pro = self._form_factor == FormFactor.AIRPODS_PRO

        if self._kind == "max":
            draw_airpods_max(painter, rect, dimmed=self._dimmed)
        elif self._kind == "case":
            draw_charging_case(
                painter,
                rect,
                is_pro=is_pro,
                led_charging=self._charging,
                dimmed=self._dimmed,
            )
        elif self._kind == "right":
            draw_earbud(painter, rect, side="right", is_pro=is_pro, dimmed=self._dimmed)
        else:
            draw_earbud(painter, rect, side="left", is_pro=is_pro, dimmed=self._dimmed)


class BatteryBarWidget(QWidget):
    """Apple-style horizontal battery indicator with charging bolt."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._level: Optional[int] = None
        self._charging = False
        self._is_dark = False
        self.setFixedSize(46, 20)

    def set_battery(self, level: Optional[int], charging: bool, is_dark: bool) -> None:
        self._level = level
        self._charging = charging
        self._is_dark = is_dark
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        body = QRectF(2, 3, 36, 14)
        cap = QRectF(39.5, 7, 2.5, 6)

        border_color = QColor("#636366") if self._is_dark else QColor("#AEAEB2")
        bg_color = QColor("#2C2C2E") if self._is_dark else QColor("#E5E5EA")

        painter.setPen(QPen(border_color, 1.3))
        painter.setBrush(bg_color)
        painter.drawRoundedRect(body, 4, 4)

        # Positive battery terminal cap
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(border_color)
        painter.drawRoundedRect(cap, 1.2, 1.2)

        if self._level is not None and 0 <= self._level <= 100:
            pct = max(0.0, min(1.0, self._level / 100.0))
            fill_w = max(3.0, (body.width() - 4.0) * pct) if self._level > 0 else 0.0
            if self._level <= 20 and not self._charging:
                fill_color = QColor("#FF3B30")
            elif self._charging:
                fill_color = QColor("#30D158")
            else:
                fill_color = QColor("#34C759")

            if fill_w > 0:
                painter.setBrush(fill_color)
                painter.drawRoundedRect(QRectF(body.x() + 2, body.y() + 2, fill_w, body.height() - 4), 2.5, 2.5)

        if self._charging:
            # Crisp mini lightning bolt centered on battery
            bolt = QPainterPath()
            cx = body.center().x()
            cy = body.center().y()
            bolt.moveTo(cx + 1.5, cy - 5.5)
            bolt.lineTo(cx - 3.5, cy + 0.5)
            bolt.lineTo(cx + 0.2, cy + 0.5)
            bolt.lineTo(cx - 1.5, cy + 5.5)
            bolt.lineTo(cx + 3.5, cy - 0.5)
            bolt.lineTo(cx - 0.2, cy - 0.5)
            bolt.closeSubpath()

            painter.setPen(QPen(QColor("#1C1C1E"), 0.8))
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawPath(bolt)


def create_tray_icon(
    battery_level: Optional[int] = None,
    connected: bool = False,
) -> QIcon:
    """Create a crisp 64x64 system tray icon showing AirPods status or battery percentage."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    if connected and battery_level is not None:
        # Rounded badge with color-coded battery percentage
        if battery_level <= 20:
            bg = QColor("#FF3B30")
        elif battery_level <= 40:
            bg = QColor("#FF9F0A")
        else:
            bg = QColor("#30D158")

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(QRectF(4, 8, 56, 48), 14, 14)

        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Segoe UI", 22 if battery_level < 100 else 18, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(QRectF(4, 8, 56, 48), Qt.AlignmentFlag.AlignCenter, f"{battery_level}")
    else:
        # Idle tray icon: sleek dark circular badge with mini AirPods pair
        painter.setPen(QPen(QColor("#48484A"), 2))
        painter.setBrush(QColor("#1C1C1E"))
        painter.drawEllipse(QRectF(4, 4, 56, 56))
        draw_earbud(painter, QRectF(8, 12, 26, 40), side="left", is_pro=True, dimmed=not connected)
        draw_earbud(painter, QRectF(30, 12, 26, 40), side="right", is_pro=True, dimmed=not connected)

    painter.end()
    return QIcon(pixmap)
