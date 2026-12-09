# Tổng quan dự án
- Đây là phần mềm lập kế hoạch và quản lý dự án (tương tự Trello, Plane), gồm frontend xây dựng bằng Next.js, backend bằng FastAPI và hỗ trợ triển khai đơn giản qua Docker.
- Hệ thống cung cấp MCP/Tools giúp các AI Agent xây dựng, cập nhật và theo dõi kế hoạch dự án một cách khoa học theo lộ trình.
- Ưu tiên mã nguồn rõ ràng, dễ bảo trì; thay đổi tối thiểu và bám sát đúng phạm vi yêu cầu.
- Luôn phản hồi bằng tiếng Việt; giữ nguyên tên biến, tên hàm, tên file, tên type/model, tên tool và các thuật ngữ kỹ thuật bằng tiếng Anh.

# Ràng buộc bắt buộc
- Không tự ý sửa file cấu hình hạ tầng/hệ thống (`Dockerfile`, `docker-compose.yml`, cấu hình build/CI), biến môi trường (`.env*`) hoặc database schema/migration ngoài phạm vi được giao nếu chưa xác nhận.
- Không hardcode API key, token, secret, connection string hoặc bất kỳ thông tin nhạy cảm nào vào mã nguồn.
- Không tự ý tạo breaking change đối với API contract hoặc MCP tool schema (tên tool, input/output schema) khi chưa thống nhất trước.
- Bám sát tài liệu thiết kế (UI/UX, kiến trúc hệ thống, API spec); nếu phát hiện bất hợp lý hoặc cần làm khác thiết kế, phải nêu rõ trước khi triển khai.
- Nếu thiếu thông tin quan trọng, mơ hồ về hành vi hệ thống/UI hoặc có rủi ro phá vỡ logic hiện tại, hãy hỏi lại hoặc cảnh báo rõ ràng trước khi sửa file.
- Viết doc comment cho mọi class, function, component và MCP tool quan trọng (dùng TSDoc/JSDoc cho TypeScript và docstring chuẩn Google cho Python), nêu rõ mục đích, tham số đầu vào (`Parameters`/`Args`), giá trị trả về (`Returns`) và side effect (nếu có).

# Quy ước code
## Đặt tên theo stack
- **Frontend (Next.js / TypeScript):** đặt tên file và thư mục theo `kebab-case` (giữ nhất quán với cấu trúc hiện có của repo), biến/hàm/property theo `camelCase`, component/type/interface theo `PascalCase`, hằng số theo `UPPER_SNAKE_CASE`.
- **Backend (FastAPI / Python):** tuân thủ PEP 8 — đặt tên file/module, thư mục, biến và hàm theo `snake_case`; class, Pydantic model và custom exception theo `PascalCase`; hằng số theo `UPPER_SNAKE_CASE`.

## Phân tách trách nhiệm
- **Frontend:** tách bạch giữa UI component, state/custom hook và tầng gọi API/service; tránh nhồi nhét logic nghiệp vụ phức tạp vào một page hoặc component quá lớn.
- **Backend:** phân tách rõ tầng `router` (HTTP/endpoint), `service` (business logic), `repository` (truy cập dữ liệu) và `schema` (Pydantic model).
- **MCP / Tools:** mỗi tool đảm nhận một mục đích rõ ràng, có description mạch lạc để AI Agent sử dụng chính xác, validate input chặt chẽ bằng schema và trả về định dạng dữ liệu nhất quán.

## Xử lý lỗi & Hiệu năng
- Xử lý lỗi tường minh tại mọi ranh giới I/O (HTTP/API, database, file system, browser storage, external service, MCP tool execution); ghi log có ngữ cảnh, trả về mã lỗi/thông báo phù hợp và tuyệt đối không nuốt lỗi im lặng (`catch` / `except` rỗng) hay làm lộ stack trace ra client.
- **Frontend:** giữ UI/animation mượt mà, hạn chế re-render thừa hoặc tác vụ nặng làm nghẽn main thread, tôn trọng cài đặt `prefers-reduced-motion` khi phù hợp.
- **Backend:** tránh gọi tác vụ I/O đồng bộ (blocking) bên trong `async def` gây nghẽn event loop; chú ý tối ưu truy vấn database (tránh N+1 query).

# Triển khai & Kiểm tra
- Đảm bảo thay đổi tương thích với quy trình build/chạy bằng Docker; cập nhật danh sách dependency và `.env.example` (không chứa giá trị thật) khi thêm thư viện hoặc biến môi trường mới.
- Sau khi hoàn tất chỉnh sửa, chạy linter, typecheck và test liên quan (nếu repo đã cấu hình); nêu rõ những kiểm tra đã chạy hoặc chưa thể thực hiện trong phản hồi.