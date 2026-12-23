# AirPods Monitor cho Windows

Ứng dụng desktop nhẹ cho **Windows 10 / 11** giúp tự động nhận diện **AirPods / Beats** qua Bluetooth Low Energy (BLE) và hiển thị popup nổi phong cách iOS kèm phần trăm pin **Tai trái (L)**, **Tai phải (R)** và **Hộp sạc (Case)**.

## Tính năng chính

- **Popup phong cách iOS**: Tự động trượt lên khi kết nối hoặc khi bạn **mở nắp hộp AirPods** gần máy tính, tự ẩn mượt mà (dừng đếm ngược khi di chuột vào).
- **Hỗ trợ đa dạng dòng máy**:
  - AirPods (thế hệ 1, 2, 3), AirPods 4 & AirPods 4 (ANC)
  - AirPods Pro (thế hệ 1, 2 Lightning & 2 USB-C)
  - AirPods Max (Lightning & USB-C)
  - Các dòng Beats dùng chip Apple (Powerbeats Pro, Beats Fit Pro, Beats Studio Buds / Buds+, Solo3, Studio3, Studio Pro)
- **Hiển thị chi tiết**: Phần trăm pin từng bên tai & hộp sạc, trạng thái **Đang sạc ⚡**, trạng thái **Đang đeo**, cường độ tín hiệu (dBm).
- **Biểu tượng khay hệ thống (System Tray)**: Hiện trực tiếp số % pin trên thanh taskbar, bấm chuột trái để bật/tắt bảng pin nhanh.
- **Lọc tín hiệu RSSI thông minh**: Tránh bắt nhầm AirPods của người ngồi gần ở quán cà phê/văn phòng.
- **Tự động theo giao diện Sáng/Tối (Light/Dark)** của Windows, hỗ trợ cảnh báo pin yếu và tự khởi động cùng Windows.

## Yêu cầu

- Windows 10 (build 1803+) hoặc Windows 11 có Bluetooth (BLE).
- Python 3.10 trở lên (nếu chạy từ mã nguồn).

## Cách chạy nhanh trên Windows

### Cách 1: Nhấn đúp `run.bat`
1. Nhấn đúp file `run.bat`.
2. Lần đầu chạy, script sẽ tự tạo môi trường ảo `.venv` và cài `PySide6` + `bleak`.
3. Ứng dụng sẽ chạy ngầm trên khay hệ thống (góc dưới bên phải thanh taskbar).

### Cách 2: Chạy bằng dòng lệnh (PowerShell / CMD)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m src.main
```

### Xem thử giao diện ngay (không cần có AirPods bên cạnh)
```powershell
python -m src.main --demo
# Hoặc chọn dòng máy cụ thể:
python -m src.main --demo airpods4
python -m src.main --demo max
```
Hoặc chuột phải vào biểu tượng trên khay hệ thống -> **Xem thử giao diện (Demo)**.

## Đóng gói thành file `.exe` độc lập

Chạy file `build_exe.bat` trên Windows. Sau khi hoàn tất, file thực thi nằm tại:
```
dist\AirPodsMonitor.exe
```

## Cấu trúc mã nguồn

- `src/models.py` — Mô hình dữ liệu thiết bị, pin và cấu hình ứng dụng.
- `src/parser.py` — Bộ giải mã gói tin BLE Apple Continuity Proximity Pairing (`0x004C` / `0x07`).
- `src/scanner.py` — Luồng quét BLE chạy nền bằng `bleak` (WinRT), lọc RSSI và nhận diện mở nắp hộp.
- `src/settings.py` — Lưu cấu hình vào `%APPDATA%\AirPodsMonitor\config.json`, nhận diện Dark Mode và đăng ký tự khởi động Windows.
- `src/ui/icons.py` — Hình vẽ vector (AirPods, AirPods Pro, AirPods Max, hộp sạc, thanh pin, icon tray).
- `src/ui/popup.py` — Cửa sổ popup nổi bo tròn, đổ bóng và hiệu ứng chuyển động mượt.
- `src/ui/tray.py` — Biểu tượng và menu chuột phải trên khay hệ thống.
- `src/ui/settings_dialog.py` — Hộp thoại cài đặt tiếng Việt.
- `tests/test_parser.py` — Bộ kiểm thử đơn vị cho bộ giải mã gói tin BLE.

## Lưu ý về giao thức BLE của Apple

- Apple phát phần trăm pin AirPods qua gói tin quảng bá BLE theo từng bước **10%** (0%, 10%, ..., 100%) — đây là giới hạn chung của giao thức Apple Continuity trên Windows/Android.
- Để Windows nhận được gói tin, máy tính cần bật **Bluetooth** (không nhất thiết phải mở cửa sổ Bluetooth Settings).
