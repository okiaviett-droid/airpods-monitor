"""Unit tests for Apple Continuity BLE AirPods packet parser and settings."""

from __future__ import annotations

import unittest

from src.models import FormFactor
from src.parser import is_airpods_packet, parse_apple_manufacturer_data


def _build_packet(
    model_id: int,
    status_byte: int,
    bat_byte: int,
    charge_case_byte: int,
    lid_byte: int = 0x01,
    color_byte: int = 0x00,
) -> bytes:
    """Construct a valid 27-byte Apple Continuity Proximity Pairing BLE payload."""
    payload = bytearray(27)
    payload[0] = 0x07  # Proximity Pairing
    payload[1] = 0x19  # Length 25
    payload[2] = 0x01
    payload[3] = (model_id >> 8) & 0xFF
    payload[4] = model_id & 0xFF
    payload[5] = status_byte
    payload[6] = bat_byte
    payload[7] = charge_case_byte
    payload[8] = lid_byte
    payload[9] = color_byte
    return bytes(payload)


class TestAirPodsParser(unittest.TestCase):
    def test_rejects_short_or_non_proximity_packets(self) -> None:
        self.assertFalse(is_airpods_packet(b""))
        self.assertFalse(is_airpods_packet(b"\x07\x19" + b"\x00" * 10))
        self.assertIsNone(parse_apple_manufacturer_data(b"\x10\x05\x01\x02\x03" + b"\x00" * 25))

    def test_parse_airpods_pro_2_usbc_normal_order(self) -> None:
        # status_byte: 0x20 (not flipped) | 0x08 (left in ear) = 0x28
        # bat_byte: Left=9 (90%), Right=7 (70%) -> 0x97
        # charge_case_byte: flags=0x05 (right charging bit0 + case charging bit2), case=6 (60%) -> 0x56
        # lid_byte: 0x03 (bit3=0 -> lid open, count=3)
        pkt = _build_packet(
            model_id=0x2420,
            status_byte=0x28,
            bat_byte=0x97,
            charge_case_byte=0x56,
            lid_byte=0x03,
        )
        status = parse_apple_manufacturer_data(pkt, address="AA:BB:CC:DD:EE:FF", rssi=-52)
        self.assertIsNotNone(status)
        assert status is not None
        self.assertEqual(status.display_name, "AirPods Pro 2 (USB-C)")
        self.assertEqual(status.model.form_factor, FormFactor.AIRPODS_PRO)
        self.assertFalse(status.is_single_battery)
        self.assertEqual(status.left.level, 90)
        self.assertFalse(status.left.charging)
        self.assertEqual(status.right.level, 70)
        self.assertTrue(status.right.charging)
        self.assertEqual(status.case.level, 60)
        self.assertTrue(status.case.charging)
        self.assertTrue(status.left_in_ear)
        self.assertFalse(status.right_in_ear)
        self.assertTrue(status.lid_open)
        self.assertEqual(status.lid_open_count, 3)
        self.assertEqual(status.lowest_bud_battery(), 70)

    def test_parse_airpods_flipped_bit(self) -> None:
        # status_byte: bit5=0 (flipped), bit1=1 (primary -> left in ear) -> 0x02
        # bat_byte: hi=8 (Right when flipped), lo=10 (Left=100% when flipped) -> 0x8A
        # charge_case_byte: flags=0x01 (bit0 -> left charging when flipped), case=0x0F (disconnected) -> 0x1F
        # lid_byte: 0x08 (bit3=1 -> lid closed)
        pkt = _build_packet(
            model_id=0x1B20,
            status_byte=0x02,
            bat_byte=0x8A,
            charge_case_byte=0x1F,
            lid_byte=0x08,
        )
        status = parse_apple_manufacturer_data(pkt, address="11:22:33:44:55:66", rssi=-60)
        assert status is not None
        self.assertEqual(status.display_name, "AirPods 4 (ANC)")
        self.assertEqual(status.left.level, 100)
        self.assertTrue(status.left.charging)
        self.assertEqual(status.right.level, 80)
        self.assertFalse(status.right.charging)
        self.assertIsNone(status.case.level)
        self.assertFalse(status.case.is_available)
        self.assertTrue(status.left_in_ear)
        self.assertFalse(status.right_in_ear)
        self.assertFalse(status.lid_open)

    def test_parse_airpods_max_single_battery(self) -> None:
        pkt = _build_packet(
            model_id=0x1F20,
            status_byte=0x20,
            bat_byte=0x8F,  # primary=80%, right=disconnected
            charge_case_byte=0x2F,  # charging=True, case=disconnected
        )
        status = parse_apple_manufacturer_data(pkt, address="99:88:77:66:55:44", rssi=-48)
        assert status is not None
        self.assertEqual(status.display_name, "AirPods Max (USB-C)")
        self.assertTrue(status.is_single_battery)
        self.assertEqual(status.primary_battery.level, 80)
        self.assertTrue(status.primary_battery.charging)
        self.assertEqual(status.summary_text(), "AirPods Max (USB-C): 80% ⚡")

    def test_unknown_model_id_fallback(self) -> None:
        pkt = _build_packet(
            model_id=0x9920,
            status_byte=0x20,
            bat_byte=0x55,
            charge_case_byte=0x0A,
        )
        status = parse_apple_manufacturer_data(pkt)
        assert status is not None
        self.assertEqual(status.display_name, "AirPods (0x9920)")
        self.assertEqual(status.left.level, 50)
        self.assertEqual(status.right.level, 50)
        self.assertEqual(status.case.level, 100)


if __name__ == "__main__":
    unittest.main()
