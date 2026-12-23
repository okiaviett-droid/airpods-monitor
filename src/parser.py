"""Apple Continuity Proximity Pairing BLE packet parser.

Decodes Bluetooth Low Energy manufacturer-specific data for Apple Inc. (0x004C),
message type 0x07 (Proximity Pairing), 27 bytes total.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from .models import AirPodsModelInfo, AirPodsStatus, BatteryReading, FormFactor

APPLE_COMPANY_ID = 0x004C
PROXIMITY_PAIRING_TYPE = 0x07
PROXIMITY_PAIRING_LENGTH = 0x19  # 25 bytes following the 2-byte header -> 27 bytes total
MIN_PACKET_LENGTH = 27

# Known Apple AirPods & Beats Model IDs (big-endian 2-byte ID at bytes 3..4)
KNOWN_MODELS: Dict[int, AirPodsModelInfo] = {
    0x0220: AirPodsModelInfo(0x0220, "AirPods (1st Gen)", FormFactor.AIRPODS),
    0x0F20: AirPodsModelInfo(0x0F20, "AirPods (2nd Gen)", FormFactor.AIRPODS),
    0x1320: AirPodsModelInfo(0x1320, "AirPods (3rd Gen)", FormFactor.AIRPODS),
    0x1920: AirPodsModelInfo(0x1920, "AirPods 4", FormFactor.AIRPODS),
    0x1B20: AirPodsModelInfo(0x1B20, "AirPods 4 (ANC)", FormFactor.AIRPODS),
    0x0E20: AirPodsModelInfo(0x0E20, "AirPods Pro", FormFactor.AIRPODS_PRO),
    0x1420: AirPodsModelInfo(0x1420, "AirPods Pro (2nd Gen)", FormFactor.AIRPODS_PRO),
    0x2420: AirPodsModelInfo(0x2420, "AirPods Pro 2 (USB-C)", FormFactor.AIRPODS_PRO),
    0x0A20: AirPodsModelInfo(0x0A20, "AirPods Max", FormFactor.AIRPODS_MAX, single_battery=True),
    0x1F20: AirPodsModelInfo(0x1F20, "AirPods Max (USB-C)", FormFactor.AIRPODS_MAX, single_battery=True),
    # Popular Beats models using the same Apple W1/H1/H2 Continuity protocol
    0x0B20: AirPodsModelInfo(0x0B20, "Powerbeats Pro", FormFactor.BEATS),
    0x1220: AirPodsModelInfo(0x1220, "Beats Fit Pro", FormFactor.BEATS),
    0x1120: AirPodsModelInfo(0x1120, "Beats Studio Buds", FormFactor.BEATS),
    0x1620: AirPodsModelInfo(0x1620, "Beats Studio Buds +", FormFactor.BEATS),
    0x0620: AirPodsModelInfo(0x0620, "Beats Solo3", FormFactor.BEATS, single_battery=True),
    0x0920: AirPodsModelInfo(0x0920, "Beats Studio3", FormFactor.BEATS, single_battery=True),
    0x1720: AirPodsModelInfo(0x1720, "Beats Studio Pro", FormFactor.BEATS, single_battery=True),
}


def _decode_battery_nibble(nibble: int) -> Optional[int]:
    """Decode a 4-bit battery level (0..10 -> 0..100%, 15 -> disconnected/None)."""
    if nibble == 0x0F or nibble > 10:
        return None
    return min(nibble * 10, 100)


def is_airpods_packet(data: bytes) -> bool:
    """Return True if raw Apple manufacturer data matches Proximity Pairing format."""
    if not data or len(data) < MIN_PACKET_LENGTH:
        return False
    return data[0] == PROXIMITY_PAIRING_TYPE and data[1] == PROXIMITY_PAIRING_LENGTH


def parse_apple_manufacturer_data(
    data: bytes,
    address: str = "",
    rssi: int = -100,
    timestamp: Optional[datetime] = None,
) -> Optional[AirPodsStatus]:
    """Parse Apple 0x004C manufacturer-specific BLE payload into AirPodsStatus.

    Args:
        data: Raw bytes from BLE advertisement manufacturer_data[0x004C].
        address: BLE MAC address or device identifier.
        rssi: Received signal strength in dBm.
        timestamp: Optional timestamp (defaults to now).

    Returns:
        AirPodsStatus if the packet is a valid AirPods/Beats Proximity Pairing packet,
        otherwise None.
    """
    if not is_airpods_packet(data):
        return None

    model_id = (data[3] << 8) | data[4]
    model = KNOWN_MODELS.get(
        model_id,
        AirPodsModelInfo(
            model_id=model_id,
            name=f"AirPods (0x{model_id:04X})",
            form_factor=FormFactor.AIRPODS,
        ),
    )

    status_byte = data[5]
    # Bit 5 (0x20) indicates which bud is broadcasting:
    # When bit 5 is 0, left and right fields are swapped.
    is_flipped = (status_byte & 0x20) == 0

    # Byte 6: battery nibbles for the two buds
    bat_hi = _decode_battery_nibble((data[6] >> 4) & 0x0F)
    bat_lo = _decode_battery_nibble(data[6] & 0x0F)

    # Byte 7: high nibble = charging flags, low nibble = case battery
    charge_flags = (data[7] >> 4) & 0x0F
    case_level = _decode_battery_nibble(data[7] & 0x0F)

    # Charging bit mapping:
    # bit 0 (0x01) -> primary/right-slot charging, bit 1 (0x02) -> secondary/left-slot charging,
    # bit 2 (0x04) -> case charging
    chg_bit0 = bool(charge_flags & 0x01)
    chg_bit1 = bool(charge_flags & 0x02)
    case_charging = bool(charge_flags & 0x04)

    # In-ear detection bits from status_byte:
    # bit 1 (0x02) -> primary in ear, bit 3 (0x08) -> secondary in ear
    in_ear_primary = bool(status_byte & 0x02)
    in_ear_secondary = bool(status_byte & 0x08)

    if is_flipped:
        left_level, right_level = bat_lo, bat_hi
        left_charging, right_charging = chg_bit0, chg_bit1
        left_in_ear, right_in_ear = in_ear_primary, in_ear_secondary
    else:
        left_level, right_level = bat_hi, bat_lo
        left_charging, right_charging = chg_bit1, chg_bit0
        left_in_ear, right_in_ear = in_ear_secondary, in_ear_primary

    # Byte 8: Lid open state & counter
    # Low 3 bits increment when lid opens; bit 3 (0x08) == 0 indicates lid is open.
    lid_byte = data[8]
    lid_open = (lid_byte & 0x08) == 0
    lid_open_count = lid_byte & 0x07

    color_code = data[9]

    return AirPodsStatus(
        address=address,
        model=model,
        left=BatteryReading(level=left_level, charging=left_charging),
        right=BatteryReading(level=right_level, charging=right_charging),
        case=BatteryReading(level=case_level, charging=case_charging),
        left_in_ear=left_in_ear,
        right_in_ear=right_in_ear,
        lid_open=lid_open,
        lid_open_count=lid_open_count,
        color_code=color_code,
        rssi=rssi,
        raw_hex=data.hex(),
        last_seen=timestamp or datetime.now(),
    )
