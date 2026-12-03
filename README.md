# TFT Trait Lab — v0.3

Giao diện desktop Windows cho TFT MILP Optimizer. Rust/Tauri 2 + Python/SciPy HiGHS. Dữ liệu Set 19.1 được kế thừa từ bản CLI; chưa xác minh lại với client hiện tại.

## Chạy nhanh trên Windows (không cần build Rust)

Cài [uv](https://docs.astral.sh/uv/getting-started/installation/) nếu chưa có. Giải nén toàn bộ ZIP, chạy `preview.cmd`. Công cụ sẽ cài Python 3.12 và SciPy vào `.venv`, mở trình duyệt tại `http://127.0.0.1:8765`. Nếu trình duyệt mở trước khi server sẵn sàng, tải lại trang. Giữ cửa sổ terminal mở; Ctrl+C để tắt. Chế độ này chạy solver Python thật, không phải mock và không sử dụng Rust.

Hoặc chạy thủ công:

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project python sync_portraits.py
uv run --no-project python preview.py
```

## Chạy ứng dụng desktop Rust/Tauri

Yêu cầu: uv, Node.js, Rust stable (`rustup`), Microsoft C++ Build Tools (Desktop development with C++) và Microsoft Edge WebView2. Xem https://v2.tauri.app/start/prerequisites/.

Mở PowerShell tại thư mục chứa `setup.ps1`, chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Hoặc thủ công:

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
npm install
npm run desktop
```

`npm run build` tạo executable không installer, không nhúng Python. Đặt `TFT_MILP_HOME` trỏ tới thư mục project nếu di chuyển executable; `.venv` hoặc `TFT_PYTHON` phải có SciPy. Chưa build/test executable Windows trong môi trường tạo source vì thiếu Cargo/Rust. Tauri API/config được đối chiếu tài liệu v2 chính thức; frontend là HTML/CSS/JS độc lập, không phải shadcn.

## Sử dụng

1. Chọn level, số ô. Chọn carry và tank bằng danh mục tìm kiếm (tướng hiển thị bằng avatar vuông, viền màu theo giá, tên nhỏ và hệ).
2. Thêm từng ấn, chọn người cầm hoặc tự động phân bổ. Mặc định Zeri cầm Hitmaker, Rell tank, không Alune. Có thể bỏ các lựa chọn mặc định.
3. Chọn tướng đã mở khóa, tướng bắt buộc hoặc loại tướng không muốn dùng.
4. Mở nâng cao để chọn số sao mặc định/ghi đè, số đồ thường carry/tank, số tank tối thiểu, số phương án và số hệ tối thiểu. Mặc định 2 đồ thường carry, 3 đồ thường tank, toàn bộ tướng 2 sao; sửa theo thực tế.
5. Bấm Tối ưu đội hình. Xem các phương án, hệ thường, phân bổ ấn, và điều kiện mở Smeech. Khi đã mở Smeech, đánh dấu nó trong danh sách đã mở khóa rồi thêm vào danh sách bắt buộc nếu muốn.

Solver chạy bất đồng bộ ở desktop. Không tự chạy khi thay đổi input; bấm lại để tránh CPU chạy nhiều lần. Chỉ gọi tối ưu trên máy local, không kết nối game client. Solver tối ưu số hệ trước, sau đó ưu tiên mốc Jazz cao nhất (mặc định), rồi điểm phụ chất lượng. Chọn **Bắt buộc kích Jazz** để chỉ nhận đội hình có Jazz, kể cả khi phải giảm số hệ; chọn **Không ưu tiên** để bỏ điểm thưởng Jazz. CLI: `--jazz-mode prefer|require|off`; không đảm bảo sức mạnh meta, vị trí chỉ gợi ý theo vai trò. Không tính Collab, không hỗ trợ Sona chọn band. Không mô phỏng mở khóa hoặc ấn tương lai. Đọc `solver.py` để xem các ràng buộc. Dữ liệu `data/*.tsv` và `ui/data.js` cần đồng bộ khi cập nhật patch (`python sync_data.py`).

## Kiểm thử

- `python -m unittest -v test_solver.py`: 10 test solver (gồm ưu tiên và bắt buộc Jazz).
- `python test_ui.py`: test Playwright Chromium qua bridge gọi HTTP preview thật; trình duyệt trong môi trường tạo file chặn điều hướng localhost nên HTML được nạp trực tiếp và IPC bridge được thay bằng HTTP qua Python. Có CDP Performance metrics. Test này không xác nhận native Tauri IPC. Cần cài playwright và chỉnh đường dẫn Chromium theo máy nếu chạy lại.
- Test Playwright dùng PNG fixture để kiểm tra 94 phần tử avatar, tải ảnh, ảnh trên đội hình và tộc hệ. Không phải test ảnh Riot thật; bản này không kèm screenshot cũ.

## Ảnh tướng

Script `sync_portraits.py` lấy manifest TFT Set 19 từ Riot Data Dragon, dùng trường `image.icon` theo tài liệu chính thức https://developer.riotgames.com/docs/tft, tải PNG vào `ui/portraits/` và lưu manifest `ui/portraits.js`. Hai script khởi động tự gọi script này; khi đã tải đủ ảnh sẽ không cần Internet. Nếu CDN không truy cập được, avatar dùng silhouette trung tính; chạy lại script để thử tải ảnh còn thiếu. Không dùng ảnh LoL hoặc mùa cũ thay thế. Môi trường tạo source không truy cập được CDN nên ZIP chưa chứa ảnh Riot, và chưa xác minh trực tiếp đủ 94 ảnh.

### Tên tộc hệ tiếng Việt

Giao diện sử dụng tên tộc hệ theo bản Việt hóa mùa 19.1; những tên riêng như Hitmaker, Jazz và Heartsteel được giữ nguyên. Có thể tìm kiếm bằng tiếng Việt có dấu, không dấu hoặc tên gốc. Solver vẫn sử dụng ID tiếng Anh.

Nguồn đối chiếu: [VNG/Riot — Tổng quan mùa 19](https://dtcl.vnggames.com/vi-vn/news/media/tft-set-19-prismatic-tour-overview/), [TFT Analytics — Tộc hệ mùa 19](https://tftanalytics.com/vi/traits). Các tên không xuất hiện trong bài tổng quan chính thức được đối chiếu với danh mục tiếng Việt của TFT Analytics; chưa xác nhận trực tiếp toàn bộ tên trong client game.
