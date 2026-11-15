# Papagoi

Papagoi là ứng dụng Windows dịch chữ trên màn hình và giọng nói bằng các model chạy cục bộ. Ứng dụng không dùng API/token và không tự tải model khi chạy. Xem [github.md](github.md) để biết lộ trình dự án và quy trình push code.

## Yêu cầu

- Windows 10/11 và Python 3.10–3.12.
- Model OCR RapidOCR có trong package `rapidocr-onnxruntime`.
- Gói ngôn ngữ Argos phù hợp với cặp ngôn ngữ muốn dịch.
- Để dịch giọng nói: model CTranslate2 tương thích faster-whisper đã chuẩn bị trên ổ đĩa và microphone hoạt động.

## Cài đặt

Tạo môi trường và cài dependencies trong giai đoạn chuẩn bị (cần có internet hoặc wheelhouse đã chuẩn bị). Khi cài xong dependencies và assets, có thể ngắt mạng để chạy ứng dụng:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Argos chỉ dịch được các cặp ngôn ngữ đã cài. Cài gói `.argosmodel` đã chuẩn bị sẵn trước khi sử dụng offline:

```powershell
python -c "import argostranslate.package as p; p.install_from_path(r'C:\offline\en_vi.argosmodel')"
```

Nếu máy đang có internet và chưa có file `.argosmodel`, có thể tải và cài riêng cặp English → Vietnamese một lần bằng package index chính thức:

```powershell
python -c "import argostranslate.package as p; p.update_package_index(); pkg=next((x for x in p.get_available_packages() if x.from_code=='en' and x.to_code=='vi'), None); assert pkg is not None, 'Không tìm thấy gói en-vi'; path=pkg.download(); p.install_from_path(path); print('Đã cài gói Argos en-vi')"
```

Lệnh đầu tiên cần internet để tải model; sau khi cài, Argos dịch offline. Nếu máy đã ngắt mạng, tải file `.argosmodel` trên một máy có internet, chép sang máy này rồi dùng lệnh `install_from_path` ở trên. Model Whisper mặc định được tìm trong `models\whisper`; thư mục phải là model CTranslate2 mà faster-whisper hỗ trợ, không phải checkpoint PyTorch bất kỳ. Có thể sửa `whisper_model_path` tại `%LOCALAPPDATA%\Papagoi\config.json`.

Vùng OCR ở phiên bản hiện tại được chọn trên màn hình chính. Trên Windows nhiều màn hình có DPI khác nhau, hãy kiểm tra lại tọa độ ROI; việc chọn ROI độc lập trên từng màn hình là phần cần mở rộng tiếp.

## Sử dụng

1. Chọn ngôn ngữ nguồn/đích; nút **⇄** đổi nhanh hai ngôn ngữ.
2. Với dịch màn hình, chọn **Dịch chữ**, bấm **Chọn vùng quét**, kéo chọn vùng phụ đề rồi bấm **Start**.
3. Với dịch giọng nói, chọn **Giọng nói**, xác nhận model Whisper local đã sẵn sàng rồi bấm **Start**.
4. Kéo overlay từ phần nền/thanh nhãn; giữ **Alt** rồi kéo trên vùng chữ để di chuyển mà không làm mất thao tác bôi chọn. Rê chuột lên card để hiện thanh công cụ ẩn: ghim nổi, độ mờ nền, ẩn/hiện văn bản nguồn, đổi cỡ chữ, tăng tương phản và ẩn overlay.
5. Chọn từ trong văn bản nguồn, nhấp chuột phải để lưu; xem lại trong **Sổ từ**. Bấm **Stop** trước khi đổi tác vụ hoặc thoát.

Cấu hình và database được lưu trong `%LOCALAPPDATA%\Papagoi\`. Không đưa database cá nhân hoặc model có giấy phép không phù hợp lên Git.

## Kiểm thử

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```
