"""Settings dialog for AirPods Monitor."""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from ..models import AppSettings


class SettingsDialog(QDialog):
    """Modal dialog to configure AirPods Monitor preferences."""

    def __init__(self, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._settings = replace(settings)
        self.setWindowTitle("Cài đặt AirPods Monitor")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(12)

        # Theme selector
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Theo giao diện Windows", "system")
        self.theme_combo.addItem("Sáng (Light)", "light")
        self.theme_combo.addItem("Tối (Dark)", "dark")
        idx = self.theme_combo.findData(self._settings.theme)
        self.theme_combo.setCurrentIndex(max(0, idx))
        form.addRow("Giao diện popup:", self.theme_combo)

        # Popup position
        self.pos_combo = QComboBox()
        self.pos_combo.addItem("Góc dưới bên phải", "bottom_right")
        self.pos_combo.addItem("Chính giữa phía dưới", "bottom_center")
        self.pos_combo.addItem("Góc trên bên phải", "top_right")
        idx = self.pos_combo.findData(self._settings.popup_position)
        self.pos_combo.setCurrentIndex(max(0, idx))
        form.addRow("Vị trí hiển thị:", self.pos_combo)

        # Auto-hide seconds
        self.hide_spin = QSpinBox()
        self.hide_spin.setRange(0, 60)
        self.hide_spin.setSuffix(" giây")
        self.hide_spin.setSpecialValueText("Không tự ẩn")
        self.hide_spin.setValue(self._settings.auto_hide_seconds)
        form.addRow("Tự ẩn popup sau:", self.hide_spin)

        # RSSI threshold slider
        rssi_row = QHBoxLayout()
        self.rssi_slider = QSlider(Qt.Orientation.Horizontal)
        self.rssi_slider.setRange(-95, -45)
        self.rssi_slider.setValue(self._settings.rssi_threshold)
        self.rssi_value_label = QLabel(f"{self._settings.rssi_threshold} dBm")
        self.rssi_value_label.setMinimumWidth(56)
        self.rssi_slider.valueChanged.connect(
            lambda v: self.rssi_value_label.setText(f"{v} dBm")
        )
        rssi_row.addWidget(self.rssi_slider, 1)
        rssi_row.addWidget(self.rssi_value_label)
        form.addRow("Ngưỡng tín hiệu (RSSI):", rssi_row)

        rssi_hint = QLabel("Giá trị cao hơn (ví dụ -65 dBm) giúp tránh bắt nhầm AirPods ở xa.")
        rssi_hint.setStyleSheet("color: #6E6E73; font-size: 11px;")
        rssi_hint.setWordWrap(True)
        form.addRow("", rssi_hint)

        # Low battery notification threshold
        self.low_bat_spin = QSpinBox()
        self.low_bat_spin.setRange(0, 50)
        self.low_bat_spin.setSingleStep(5)
        self.low_bat_spin.setSuffix("%")
        self.low_bat_spin.setSpecialValueText("Tắt cảnh báo")
        self.low_bat_spin.setValue(self._settings.low_battery_alert)
        form.addRow("Cảnh báo pin yếu:", self.low_bat_spin)

        # Checkboxes
        self.cb_connect = QCheckBox("Tự hiện popup khi phát hiện AirPods kết nối")
        self.cb_connect.setChecked(self._settings.auto_popup_on_connect)
        form.addRow("", self.cb_connect)

        self.cb_lid = QCheckBox("Tự hiện popup khi mở nắp hộp sạc")
        self.cb_lid.setChecked(self._settings.auto_popup_on_lid_open)
        form.addRow("", self.cb_lid)

        self.cb_autostart = QCheckBox("Tự động chạy cùng Windows")
        self.cb_autostart.setChecked(self._settings.start_with_windows)
        form.addRow("", self.cb_autostart)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lưu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_settings(self) -> AppSettings:
        return AppSettings(
            theme=self.theme_combo.currentData(),
            popup_position=self.pos_combo.currentData(),
            auto_hide_seconds=self.hide_spin.value(),
            rssi_threshold=self.rssi_slider.value(),
            auto_popup_on_connect=self.cb_connect.isChecked(),
            auto_popup_on_lid_open=self.cb_lid.isChecked(),
            start_with_windows=self.cb_autostart.isChecked(),
            low_battery_alert=self.low_bat_spin.value(),
        )
