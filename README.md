# Lab 01 — Architecting Latency Hiding

## 1. Thông tin chung

- **Thông tin trường**: Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh.
- **Thông tin môn học phần**: INT1405 Hệ thống Phân tán

## 2. Thông tin sinh viên

| Họ và tên | Mã sinh viên | Lớp | Email trường |
|---|---|---|---|
| Nguyễn Văn Quyến | N23DCCN049 | D23CQCNPM01 | n23dccn049@student.ptithcm.edu.vn |

## 3. Đề bài và mục tiêu

**Bài thực hành thuộc Chương 1 — Tổng quan về hệ thống phân tán — Nguyên lý, kiến trúc và mô hình**  
*The Illusion of One — An Overview of Distributed Systems: Principles, Architectures, and Paradigms*

Thiết kế biểu mẫu đăng ký có hai cách kiểm tra dữ liệu. Đo thời gian phản hồi với dữ liệu đúng và sai, đếm số yêu cầu HTTP và giải thích vì sao server vẫn phải kiểm tra lại.

**Vị trí đề bài** — Slide 21 của bài giảng.

Backend dùng Python standard library; giao diện dùng HTML/CSS và JavaScript thuần cho phần kiểm tra tại client, gửi API và đo thời gian. Không cần cài thư viện ngoài, framework hoặc cơ sở dữ liệu.

### Đối chiếu yêu cầu slide

| Yêu cầu | Phần thực hiện |
| --- | --- |
| Task 1: form đăng ký, kiểm tra tại server; quan sát độ trễ khi gửi dữ liệu sai | `index.html`, nút **kiểm tra ở server**; `POST /api/register` trong `server.py` kiểm tra sau khi mô phỏng WAN |
| Task 2: chuyển code kiểm tra định dạng tới client bằng JavaScript, trước khi truyền dữ liệu | `validateRegistration()` trong `static/app.js`; dữ liệu sai được trả lỗi tại client với **0 request đăng ký** |
| Task 3: đo và so sánh hiệu năng | `performance.now()` đo từng luồng; hai thẻ kết quả hiện thời gian, số request; dòng tổng kết tính chênh lệch ms và % cho dữ liệu sai |
| Task 3: giải thích giả định sai nào được giảm tác động | Phần giải thích trên giao diện và bảng 8 giả định bên dưới |
| Thiết kế tách client–server để che giấu độ trễ WAN | Client xử lý lỗi định dạng cục bộ; chỉ dữ liệu đúng mới cần chờ phản hồi từ server |

Phạm vi là **demo kiểm tra đăng ký**, không phải hệ thống quản lý tài khoản: không lưu tài khoản, mật khẩu, cookie hoặc dữ liệu biểu mẫu. Nhận HTTP 201 nghĩa là đăng ký demo thành công, không tạo bản ghi bền vững. Hãy dùng dữ liệu giả.

## 4. Kiến trúc và nguyên lý hoạt động

### Sơ đồ kiến trúc client–server

```mermaid
flowchart LR
    subgraph Browser["Trình duyệt"]
        Form["Form đăng ký"] --> Mode{"Chế độ"}
        Mode -->|Kiểm tra tại client| JS{"JavaScript kiểm tra định dạng"}
        JS -->|Sai| Local["Hiện lỗi ngay · 0 POST"]
        JS -->|Đúng| Send["POST /api/register"]
        Mode -->|Chỉ kiểm tra ở server| Send
        View["Hiện kết quả và thời gian"]
    end
    subgraph Backend["HTTP server · Python"]
        Delay["Mô phỏng tổng độ trễ WAN"] --> Check{"validate_registration"}
        Check -->|Đúng| OK["201 Created"]
        Check -->|Sai| Bad["422 Unprocessable Entity"]
    end
    Send -->|JSON| Delay
    OK -->|JSON| View
    Bad -->|JSON| View
```

Với cùng một email sai, kiểm tra tại client tránh được một lượt gửi và chờ phản hồi (RTT). Khi dữ liệu đúng, cả hai luồng đều phải chờ server. Server luôn tự kiểm tra các trường vì người dùng có thể tắt JavaScript hoặc gửi POST trực tiếp. Độ trễ mặc định 1.500 ms mô phỏng cả lượt đi và về, chỉ cộng một lần cho mỗi POST.

### Liên hệ 8 giả định sai của Peter Deutsch

Giữ nguyên cách liệt kê trong **slide 9**:

| Giả định sai | Liên hệ với local validation |
| --- | --- |
| 1. The network is reliable | Không giải quyết độ tin cậy. Gửi dữ liệu đúng vẫn có thể mất kết nối; giao diện báo lỗi mạng và cho phép thử lại. |
| 2. The network is secure | Không giải quyết bảo mật mạng. Client có thể bị sửa hoặc bỏ qua; server bắt buộc kiểm tra lại. Demo localhost không triển khai TLS. |
| 3. The network is homogeneous | Không giải quyết tính không đồng nhất của mạng. |
| 4. The topology does not change | Không giải quyết việc topology thay đổi. |
| 5. Latency is zero | **Liên hệ chính**: dữ liệu sai không phải đi qua WAN để biết lỗi. Phản hồi cục bộ che giấu tác động của độ trễ đối với việc kiểm tra định dạng. |
| 6. Bandwidth is infinite | Liên hệ phụ: không gửi dữ liệu sai làm giảm số request và lượng dữ liệu truyền. Demo đếm request, không đo byte hay throughput. |
| 7. Transport cost is zero | Liên hệ phụ: tránh khứ hồi không cần thiết giảm tài nguyên truyền và xử lý. Demo không đo tiền hoặc chi phí hạ tầng. |
| 8. There is one administrator | Không giải quyết việc có nhiều miền quản trị. |

Local validation **không làm độ trễ mạng biến mất**. Nó chuyển một phần công việc về nơi người dùng đang thao tác, để người dùng sửa lỗi ngay. Quyết định đăng ký cuối cùng vẫn thuộc server. Đây là cách tách trách nhiệm client–server để duy trì trải nghiệm thống nhất (“The Illusion of One”), trong giới hạn vật lý về độ trễ được nhắc ở slide 6 và kỹ thuật “shipping code to the client” ở slide 10.

## 5. Cấu trúc mã nguồn

### Cấu trúc và luồng đọc code

```text
.
├── screenshots/
│   ├── 01-invalid.png
│   └── 02-valid.png
├── .gitignore
├── server.py          # HTTP server, API và kiểm tra dữ liệu tại server
├── index.html         # Form chung, hai thẻ kết quả, phần giải thích
├── static/
│   ├── style.css      # Giao diện đơn giản, hỗ trợ màn hình nhỏ
│   └── app.js         # Kiểm tra client, fetch bất đồng bộ, đo và so sánh
├── test_server.py     # Kiểm thử quy tắc và HTTP thật bằng unittest
└── README.md          # Hướng dẫn chạy, demo và phân tích yêu cầu slide
```

API:

| Endpoint | Chức năng |
| --- | --- |
| `GET /` | Trả giao diện |
| `GET /api/config` | Trả `delay_ms` để hiển thị cấu hình |
| `POST /api/register` | Nhận JSON gồm `username`, `email`, `password`; trả 201 khi hợp lệ, 422 khi sai định dạng |

Tên và email được bỏ khoảng trắng hai đầu trước khi kiểm tra; mật khẩu giữ nguyên. Email dùng quy tắc định dạng đơn giản cho demo, không kiểm tra tồn tại hộp thư. Quy tắc ở Python và JavaScript tương ứng nhau. `novalidate` trên form cố ý tắt kiểm tra sẵn của trình duyệt, để cách chỉ kiểm tra ở server thực sự gửi được dữ liệu sai.

Đọc `validate_registration()` trước, sau đó `validateRegistration()` và `run()` để thấy rõ phần công việc chuyển từ server sang client. Không có thao tác lưu, logging mật khẩu hay thư viện frontend.

## 6. Cài đặt và chạy chương trình

Dùng Python 3.10 trở lên và trình duyệt hiện đại. Sau khi clone hoặc giải nén repository, mở terminal tại thư mục gốc chứa `README.md` và `server.py`. Chương trình chỉ dùng thư viện chuẩn của Python.

```powershell
python server.py
```

Mở **http://127.0.0.1:8000**. Dừng server bằng `Ctrl+C`.

Đổi độ trễ khứ hồi mô phỏng và cổng:

```powershell
python server.py --port 8001 --delay-ms 2500
```

`--delay-ms` từ 0 đến 5000, mặc định 1500 ms. Khi đổi cấu hình, dừng tiến trình cũ và chạy lại. Một lần `sleep` ở API mô phỏng **tổng độ trễ cộng thêm của cả một lần khứ hồi**, không phải độ trễ mỗi chiều. Trang HTML, CSS, JavaScript và API đọc cấu hình không bị thêm độ trễ.

## 7. Kịch bản kiểm thử và kết quả

### Các bước trình bày bài lab

1. Bấm **Mẫu sai** rồi **So sánh hai cách**. Tên `a!`, email `email-sai`, mật khẩu `123` đều sai. Client hiện đủ ba lỗi ngay, không gửi request đăng ký. Server phải đợi khoảng 1500 ms mới trả các lỗi tương tự.
2. Đọc thời gian trên hai thẻ và dòng chênh lệch. Có thể chỉ chạy từng cách bằng hai nút riêng. Chỉ kết quả cùng một bộ dữ liệu được dùng để tính chênh lệch; sửa dữ liệu sẽ xóa kết quả cũ.
3. Bấm **Mẫu đúng** rồi **So sánh hai cách**. Cả hai đều gửi một request, chờ khoảng 1500 ms và nhận thông báo thành công. Client không thể tự quyết định việc đăng ký đã thành công.
4. Thử xóa từng trường hoặc nhập mật khẩu dưới 8 ký tự. Để trống cũng là dữ liệu sai. Thử lại với `--delay-ms 0` và `--delay-ms 2500` để thấy ảnh hưởng của WAN.
5. Dùng tab **Network** của DevTools để kiểm chứng: dữ liệu sai khi chỉ chạy client tạo **0 POST**; chạy server tạo **1 POST**; so sánh dữ liệu đúng tạo **2 POST**. GET lấy cấu hình lúc tải trang không nằm trong số request đăng ký.
6. Gửi trực tiếp dữ liệu sai đến API bằng lệnh dưới: server vẫn từ chối dù bỏ qua JavaScript.

```powershell
$body = @{ username = 'a!'; email = 'sai'; password = '123' } | ConvertTo-Json
Invoke-WebRequest -Uri http://127.0.0.1:8000/api/register -Method Post -ContentType 'application/json' -Body $body
```

Kết quả mong đợi: **HTTP 422**, `ok: false`, ba lỗi trong `errors`, sau độ trễ mô phỏng. PowerShell có thể hiển thị HTTP 422 dưới dạng lỗi lệnh; đây là phản hồi từ chối dữ liệu theo thiết kế.

### Cách đo và diễn giải

- Luồng server: bắt đầu đo → POST → trễ WAN mô phỏng → kiểm tra ở Python → đọc JSON → dừng đo.
- Luồng client với dữ liệu sai: bắt đầu đo → kiểm tra bằng JavaScript → dừng đo; không POST.
- Luồng client với dữ liệu đúng: bắt đầu đo → kiểm tra bằng JavaScript → POST → trễ mô phỏng → server kiểm tra lại → đọc JSON → dừng đo.
- Hai luồng được khởi chạy độc lập bằng `Promise.all`, nên lỗi cục bộ xuất hiện trong lúc luồng server vẫn đang chờ. Python dùng `ThreadingHTTPServer` để hai POST hợp lệ không phải xếp hàng vì server chỉ có một luồng.

Công thức cho cùng dữ liệu sai:

```text
Chênh lệch (ms) = T_server - T_client
Tỷ lệ giảm (%) = (T_server - T_client) / T_server × 100
```

Kỳ vọng khi cấu hình 1500 ms:

| Dữ liệu | Chỉ server | Client trước, server sau | Request đăng ký mỗi cách |
| --- | --- | --- | --- |
| Sai định dạng | Khoảng 1500 ms cộng overhead | Thường dưới vài ms | 1 so với 0 |
| Đúng định dạng | Khoảng 1500 ms cộng overhead | Khoảng 1500 ms cộng overhead | 1 so với 1 |

Đây là **kỳ vọng**. Khi tự ghi báo cáo, có thể chạy mỗi trường hợp 5 lần, ghi thời gian, lấy trung bình rồi áp dụng công thức trên. Tránh vừa đo vừa thay đổi Network throttling hoặc cấu hình server.

#### Số đo thực tế khi kiểm tra bài lab

Đo bằng Chrome headless trên máy hiện tại, cấu hình `--delay-ms 1500`. Mỗi hàng dưới là một lượt so sánh, không phải trung bình nhiều lượt:

| Dữ liệu | Thời gian chỉ server | Thời gian client trước | Số POST chỉ server / client trước |
| --- | --- | --- | --- |
| Mẫu sai | 1503,50 ms | 0,20 ms | 1 / 0 |
| Mẫu đúng | 1503,90 ms | 1503,70 ms | 1 / 1 |

Với mẫu sai, local validation giảm khoảng **1503,30 ms**, tương đương **99,99%** thời gian phản hồi ở lượt đo này. Với mẫu đúng, chênh lệch chỉ **0,20 ms**, không có tiết kiệm một lần khứ hồi. Số liệu sẽ thay đổi khi chạy lại.

Phép đo gồm thời gian xử lý, truyền HTTP localhost và lịch chạy của trình duyệt; độ phân giải đồng hồ có thể khiến kiểm tra client hiển thị 0.00 ms. Đó không có nghĩa thời gian thực bằng không. Mô phỏng tại API không tái hiện đầy đủ một WAN thực: không có jitter, packet loss hay giới hạn băng thông. Với dữ liệu đúng, chênh lệch nhỏ hoặc âm là bình thường và không chứng minh giảm được WAN latency.

### Kiểm thử

Chạy từ thư mục gốc của repo:

```powershell
python -m unittest -v
```

Các test gồm dữ liệu đúng/sai, ranh giới độ dài, thiếu trường, sai kiểu dữ liệu, file tĩnh, cấu hình, HTTP 201/422, JSON lỗi, giới hạn request và xác nhận API vẫn kiểm tra khi bỏ qua client. Test dùng cổng tự chọn và độ trễ 80 ms để chạy nhanh; ứng dụng demo vẫn mặc định 1500 ms.

Kết quả xác minh: **8 test Python đạt**; JavaScript qua kiểm tra cú pháp `node --check static/app.js`. Đã kiểm tra trên Chrome: lỗi client xuất hiện trước phản hồi server, số POST đúng như bảng, dữ liệu sửa làm xóa kết quả cũ, mất kết nối hiển thị lỗi và mở lại nút thử, không có JavaScript exception. Đã xem ảnh giao diện ở độ rộng 1200 px và 390 px; màn hình nhỏ không bị tràn ngang.

## 8. Minh chứng thực thi

Xem bảng số đo thực tế ở mục 7 và đối chiếu số POST trong tab Network của trình duyệt.

### Hình ảnh minh chứng

**Hình 1. Kiểm tra dữ liệu sai**

![Kiểm tra dữ liệu sai](screenshots/01-invalid.png)

Trình duyệt báo lỗi sau 0,10 ms và không gửi POST. Khi chỉ kiểm tra ở server, cùng mẫu sai mất 1.503,60 ms trong lần đo này.

**Hình 2. Kiểm tra dữ liệu hợp lệ**

![Kiểm tra dữ liệu hợp lệ](screenshots/02-valid.png)

Cả hai cách đều gửi một yêu cầu đăng ký. Client vẫn phải chờ server xác nhận nên thời gian phản hồi gần bằng nhau.

## 9. Nhận xét và kết luận

Với mẫu sai, trình duyệt phát hiện lỗi mà không gửi POST. Với mẫu đúng, cả hai cách đều cần một lượt trao đổi với server.
