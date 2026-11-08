# Papagoi — Lộ trình phát triển và push code

**Papagoi** là ứng dụng dịch lớp phủ trên Windows, chạy offline sau khi được cài đặt đầy đủ. Tên gọi biến tấu từ *Papago* và *Papagaio* (tiếng Bồ Đào Nha: con vẹt); biểu tượng phù hợp là một chú vẹt thân thiện.

> **Phạm vi mục tiêu:** xử lý ảnh màn hình, nhận diện giọng nói, dịch, lưu cache và sổ từ vựng đều chạy cục bộ. Ứng dụng không gọi API, không cần token và không kết nối mạng trong lúc sử dụng. Các thư viện, model OCR/STT và gói ngôn ngữ dịch phải được chuẩn bị trên máy trước khi ngắt mạng.

## 1. Cấu hình đã chốt

- **Hệ điều hành:** Windows 10/11.
- **Ngôn ngữ:** Python; dùng một codebase Python cho ứng dụng.
- **Giao diện:** PyQt6.
- **Chụp màn hình:** `mss`, chỉ chụp vùng ROI do người dùng chọn.
- **OCR offline:** RapidOCR với model ONNX được lưu cục bộ.
- **Nhận diện giọng nói offline:** `faster-whisper`, nạp model từ đường dẫn cục bộ; không dùng chế độ tự tải model.
- **Dịch offline:** `argostranslate` với các gói ngôn ngữ đã cài cục bộ.
- **Lưu trữ:** SQLite, cơ sở dữ liệu `vocab_and_cache.db`.
- **Đóng gói dự kiến:** PyInstaller; kiểm tra riêng việc đóng gói model và dữ liệu Argos.

### Điều kiện để thực sự offline

1. Tải/cài dependencies, model RapidOCR, model Whisper và gói ngôn ngữ Argos trong bước chuẩn bị, sau đó cấu hình ứng dụng trỏ tới các tệp cục bộ.
2. Không gọi các hàm tự tải model/gói dịch khi chạy. Thiếu model hoặc cặp ngôn ngữ phải hiện thông báo hướng dẫn rõ ràng, không tự chuyển sang dịch vụ online.
3. Có thể phân phối model riêng theo dung lượng và giấy phép; ghi rõ hướng dẫn chuẩn bị model. Không đưa model lớn vào Git nếu vượt giới hạn hoặc điều khoản giấy phép không cho phép.
4. Kiểm chứng chế độ offline bằng cách tắt mạng và chạy các luồng OCR, dịch, STT, tra cache và lưu từ vựng.

## 2. Chức năng theo phạm vi

### Bản đầu tiên

- Cửa sổ điều khiển: chọn ngôn ngữ nguồn/đích, chế độ dịch màn hình, Start/Stop.
- Overlay luôn nổi, nền/độ mờ tùy chỉnh, ROI có thể kéo và đổi kích thước.
- Chụp ROI định kỳ, OCR nội dung, bỏ qua kết quả trống hoặc không đổi, dịch và hiển thị trên overlay.
- Chạy OCR/dịch ngoài luồng giao diện để cửa sổ không bị treo.
- Báo lỗi cụ thể khi thiếu model OCR, thiếu gói dịch hoặc không hỗ trợ cặp ngôn ngữ.

### Sổ từ vựng và cache

- Chọn/bôi đen từ hoặc cụm từ trong nội dung hiển thị, bấm lưu.
- Lưu từ/cụm từ gốc, nghĩa tiếng Việt, cặp ngôn ngữ, câu phụ đề ngữ cảnh và thời điểm lưu.
- Cửa sổ từ vựng có tìm kiếm và trạng thái “chưa thuộc/đã thuộc”.
- Cache bản dịch offline theo nội dung và cặp ngôn ngữ; cache không thay thế kết quả dịch nếu dữ liệu đầu vào khác.
- SQLite dùng migration/schema version để nâng cấp an toàn; tránh ghi DB đồng thời từ nhiều luồng.

### Chế độ giọng nói

- Chọn thiết bị microphone và trạng thái thu âm rõ ràng.
- Nhận diện bằng model Whisper cục bộ, chuyển văn bản qua cùng bộ dịch Argos rồi hiển thị trên overlay.
- Có thể dừng thu âm/nhận diện từ cửa sổ điều khiển; không lưu âm thanh trừ khi người dùng chủ động bật tính năng đó trong tương lai.

## 3. Cấu trúc thư mục dự kiến

```text
papagoi/
├── main.py
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── github.md
├── .gitignore
├── papagoi/
│   ├── config.py
│   ├── core/
│   │   ├── screen_ocr.py
│   │   ├── voice_stt.py
│   │   └── translator_offline.py
│   ├── storage/
│   │   ├── db.py
│   └── ui/
│       ├── control_panel.py
│       ├── overlay_window.py
│       └── vocab_window.py
├── models/
│   └── README.md
├── tests/
│   ├── test_db.py
│   └── test_text_change_filter.py
```

`models/` chỉ chứa model nếu dung lượng và giấy phép cho phép. Nếu không, cung cấp hướng dẫn đặt model tại thư mục dữ liệu người dùng; không commit file model lớn hoặc dữ liệu cá nhân. Cấu hình và database runtime nằm trong `%LOCALAPPDATA%\Papagoi\`, ngoài thư mục cài đặt để không mất khi cập nhật ứng dụng.

## 4. Lộ trình triển khai

### Giai đoạn 0 — Khởi tạo và xác nhận môi trường

- [ ] Tạo cấu trúc package, môi trường Python và danh sách dependencies có phiên bản đã kiểm thử.
- [ ] Chốt vị trí lưu cấu hình, model và database; tạo `.gitignore`.
- [ ] Viết README về cài đặt, model cần chuẩn bị, giấy phép model và cách xác nhận app không dùng mạng.
- [ ] Kiểm tra khả năng chạy từng thư viện trên Windows, gồm PyQt6, RapidOCR/ONNX Runtime, Argos Translate và faster-whisper.

**Hoàn tất khi:** app khởi động được trên Windows và báo rõ tài nguyên offline nào chưa được cài.

### Giai đoạn 1 — OCR màn hình và overlay (MVP)

- [ ] Tạo cửa sổ điều khiển PyQt6 với chọn ngôn ngữ, chế độ màn hình và Start/Stop.
- [ ] Tạo overlay always-on-top, trong suốt có thể chỉnh độ mờ; cho phép kéo/đổi kích thước ROI.
- [ ] Chụp ROI bằng `mss`; đưa OCR và dịch vào worker/thread, không chặn UI.
- [ ] Chạy RapidOCR bằng model cục bộ; dịch bằng gói Argos cục bộ.
- [ ] Hiển thị kết quả, trạng thái đang chạy và lỗi có thể xử lý; Stop phải kết thúc worker an toàn.
- [ ] Kiểm thử các trường hợp ROI ngoài màn hình, không nhận diện được chữ, thiếu model/gói dịch và đóng ứng dụng khi đang chạy.

**Hoàn tất khi:** dịch được chữ từ ROI sang overlay khi tắt mạng; Start/Stop ổn định.

### Giai đoạn 2 — Lưu trữ, cache và từ vựng

- [ ] Thiết kế schema SQLite có version: settings, translation cache và vocabulary.
- [ ] Thêm thao tác lưu từ/cụm từ kèm nghĩa, cặp ngôn ngữ, câu ngữ cảnh và thời điểm.
- [ ] Làm vùng văn bản có thể chọn/bôi đen trên overlay và nút lưu từ nhanh.
- [ ] Làm cửa sổ sổ từ vựng: danh sách, tìm kiếm, đánh dấu đã thuộc/chưa thuộc.
- [ ] Thêm kiểm thử DB cho tạo/cập nhật dữ liệu, truy vấn tìm kiếm và migration.

**Hoàn tất khi:** dữ liệu còn nguyên sau khi khởi động lại và người dùng ôn/tìm được từ đã lưu.

### Giai đoạn 3 — Lọc nội dung và độ ổn định OCR

- [ ] Chuẩn hóa văn bản OCR và bỏ kết quả rỗng/trùng.
- [ ] Chỉ dịch khi nội dung thay đổi đủ mức cần thiết; tránh nhấp nháy khi OCR dao động nhẹ.
- [ ] Giới hạn tần suất chụp/nhận diện và xử lý lỗi worker mà không làm treo giao diện.
- [ ] Lưu/cập nhật vị trí ROI và các tùy chọn giao diện.
- [ ] Kiểm tra nhiều độ phân giải, scaling DPI và nhiều màn hình trên Windows.

**Hoàn tất khi:** phụ đề đứng yên không bị dịch lặp liên tục; thay đổi nội dung được cập nhật mượt.

### Giai đoạn 4 — Nhận diện giọng nói offline

- [ ] Thêm lựa chọn chế độ giọng nói và microphone.
- [ ] Nạp faster-whisper từ model local path; tắt mọi hành vi tải model tự động.
- [ ] Đưa thu âm/STT vào worker riêng; hỗ trợ Start/Stop và báo trạng thái quyền/thiết bị.
- [ ] Chuyển kết quả nhận diện qua cùng bộ dịch Argos và hiển thị trên overlay.
- [ ] Kiểm thử không có microphone, model thiếu, dừng giữa phiên và chạy khi không có mạng.

**Hoàn tất khi:** một câu nói được nhận diện và dịch hoàn toàn cục bộ, có thể dừng an toàn.

### Giai đoạn 5 — Đóng gói, kiểm thử offline và phát hành

- [ ] Đóng gói bản Windows bằng PyInstaller; xác nhận đường dẫn model, cấu hình và database hoạt động sau đóng gói.
- [ ] Quyết định cách phân phối model/gói Argos (đi kèm hay tải/đặt riêng trước khi offline), kèm thông tin dung lượng và giấy phép.
- [ ] Kiểm thử trên máy Windows sạch, không có môi trường Python phát triển.
- [ ] Chạy smoke test toàn bộ chức năng trong trạng thái ngắt mạng.
- [ ] Viết hướng dẫn cài đặt, cấu hình model, khắc phục lỗi và gỡ cài đặt.
- [ ] Tạo GitHub Release chỉ sau khi kiểm thử và rà soát nội dung phân phối.

**Hoàn tất khi:** người dùng cài được theo hướng dẫn và các chức năng cốt lõi chạy khi máy không có mạng.

## 5. Kiểm thử và tiêu chí chấp nhận

- **Offline:** ngắt mạng trước khi mở app; OCR, dịch, cache và lưu từ vẫn hoạt động. STT cũng hoạt động nếu model local đã được chuẩn bị.
- **Không tự tải:** xóa/đổi đường dẫn model thử nghiệm phải tạo lỗi hướng dẫn rõ, không kích hoạt network fallback.
- **UI:** Start/Stop nhiều lần, đóng app khi đang xử lý, di chuyển ROI và đổi DPI không làm treo/crash.
- **Dữ liệu:** từ vựng/cấu hình/cache tồn tại qua lần khởi động; lỗi DB được báo rõ.
- **Chất lượng:** nội dung màn hình không đổi không kích hoạt dịch lặp; nội dung mới được cập nhật.
- **Phát hành:** bản đóng gói chạy trên Windows sạch và không phụ thuộc Python đã cài sẵn.

## 6. Quy tắc Git và quy trình push

### Trước khi push

1. Không commit token, thông tin cá nhân, database thật, âm thanh/ảnh chụp của người dùng hoặc model chưa rõ giấy phép.
2. Đưa môi trường ảo, cache, file build và database runtime vào `.gitignore`.
3. Kiểm tra `git status`, rà soát diff và chạy các kiểm thử liên quan.
4. Commit theo từng giai đoạn, dùng thông điệp ngắn mô tả thay đổi, ví dụ:
   - `chore: initialize Papagoi project`
   - `feat: add offline OCR overlay`
   - `feat: add vocabulary storage`
   - `feat: add offline speech translation`
   - `docs: document offline setup and release`

### Push repository mới lên GitHub

Tạo repository GitHub trống trước, sau đó chạy trong thư mục dự án (thay URL bằng repository của bạn):

```powershell
git init
git add .
git diff --cached --check
git status
git commit -m "chore: initialize Papagoi project"
git branch -M main
git remote add origin https://github.com/<USERNAME>/papagoi.git
git push -u origin main
```

### Push các thay đổi tiếp theo

```powershell
git status
git diff --check
git add <cac-file-da-xem-xet>
git diff --cached
git commit -m "feat: describe the change"
git push
```

Chỉ stage những file thuộc thay đổi dự định. Nếu remote đã có commit ban đầu, đồng bộ/kiểm tra lịch sử trước khi push; không ghi đè lịch sử bằng force push khi chưa chủ động xử lý xung đột.

## 7. Thứ tự ưu tiên đề xuất

1. Hoàn tất **Giai đoạn 0 và 1** để có MVP OCR + dịch offline.
2. Làm **Giai đoạn 2** để người dùng lưu và ôn từ vựng.
3. Ổn định OCR ở **Giai đoạn 3**.
4. Bổ sung STT ở **Giai đoạn 4**.
5. Đóng gói và phát hành sau **Giai đoạn 5**.

Mỗi giai đoạn nên được kiểm thử, cập nhật README và push thành commit riêng; không đưa tính năng chưa kiểm chứng offline vào bản phát hành.
