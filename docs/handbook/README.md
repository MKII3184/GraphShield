# 📚 GraphShield v4.0 — Cẩm Nang Toàn Tập Từ Con Số 0 Đến Mức Production

> **Dành cho ai?** Dành cho bất kỳ ai bắt đầu từ con số 0 (chưa rành nghiệp vụ ngân hàng, chưa rành thuật toán đồ thị, chưa rành mật mã hay triển khai production) nhưng muốn **hiểu sâu từng dòng nghiệp vụ, từng công thức toán học, từng cơ chế bảo mật và từng hàm code** của hệ thống **GraphShield v4.0 Production** để tự tin vận hành, giải thích và bảo vệ đồ án trước mọi câu hỏi hóc búa của hội đồng.
>
> **Bản in / Sách đọc offline (Word `.docx`):** [`docs/GraphShield_Technical_Handbook.docx`](../GraphShield_Technical_Handbook.docx)

---

## 1. Hiểu Toàn Bộ Dự Án GraphShield Trong 60 Giây

Hãy tưởng tượng một giao dịch chuyển tiền nhanh qua **VietQR / NAPAS 24/7** giống như một chuyến xe máy chạy xuyên thành phố từ ngân hàng này sang ngân hàng khác chỉ mất **1–2 giây**.

1. **Vấn đề thực tế ở Việt Nam:** Từ 01/07/2024, **Quyết định 2345/QĐ-NHNN** bắt buộc quét khuôn mặt đối chiếu CCCD gắn chip nếu chuyển trên **10 triệu VND/lần** hoặc **20 triệu VND/ngày**. Kẻ lừa đảo không bỏ cuộc — chúng đổi bài sang **Smurfing (băm nhỏ dòng tiền)**: lừa nạn nhân chuyển 4 lệnh liên tiếp `9.2–9.8 triệu` (né sinh trắc học!) vào 4 **tài khoản rác (Mule Accounts)** mới mở vài ngày, rồi dồn toàn bộ về 1 **tài khoản Trùm (`MASTER_ATM`)** và rút sạch tiền mặt trong **60–180 giây**. Ngoài ra còn có **Rửa tiền vòng tròn** (`VCB → MB → TCB → VPB → VCB`) để xóa dấu vết nguồn gốc.
2. **Tại sao ngân hàng truyền thống bị "mù"?** Cơ sở dữ liệu dạng bảng truyền thống (SQL RDBMS) chỉ soi từng dòng giao dịch lẻ tẻ. Khi thấy một lệnh `9.5 triệu`, SQL bảo *"nhỏ hơn 10 triệu, hợp lệ!"*. Còn nếu bắt SQL ghép nhiều tầng (`SELF-JOIN` 4–5 bước) để nhìn bức tranh tổng thể, tốc độ chậm theo cấp số mũ (tới **94.64 ms** ở 5 tầng trên 5.000 dòng — sát ngưỡng nghẽn **100 ms** của Core Banking).
3. **GraphShield v4.0 làm gì?** GraphShield đóng vai trò một **Trạm Gác Thông Minh (Middleware)** đứng ngay giữa Cổng thanh toán (VietQR / NAPAS) và Core Banking:
   - **Biến dòng giao dịch thành Đồ thị theo thời gian trong RAM (`TemporalTransactionGraph`)**: Mỗi tài khoản là 1 **Đỉnh (Node)**, mỗi lệnh chuyển tiền có mốc thời gian là 1 **Cạnh có hướng (Directed Edge)**.
   - **Chạy 4 cơ chế phát hiện song song trong ~12 ms** (nhanh gấp **7.7 lần** SQL ở 5 tầng): (1) Bắt ổ **Smurfing Fan-out → Fan-in**, (2) Bắt **Rửa tiền vòng tròn** bằng **Tarjan's SCC không đệ quy**, (3) Đo **Tốc độ rút ruột (`Drain Velocity`) + Miễn trừ Merchant hợp lệ (`0% chặn nhầm`)**, (4) Chấm **Điểm Rủi ro Giải thích được (0–99)** kết hợp Học máy **`IsolationForest`**.
   - **Bảo vệ nạn nhân & Phong tỏa ổ tội phạm tức thì**: Gán `PROTECTIVE_HOLD` cho nạn nhân, đồng thời phát **Điện mật NAPAS 24/7 ký số HMAC-SHA256** phong tỏa toàn bộ tài khoản rác + tài khoản trùm trước khi tiền kịp ra khỏi cây ATM.
   - **Đạt chuẩn Production Ngân hàng**: Mã hóa dữ liệu định danh bằng **AES-256-GCM** + ẩn danh 1 chiều **Salted HMAC-SHA256** (tuân thủ Nghị định 13/2023/NĐ-CP), ghi **Sổ cái kiểm toán chuỗi băm SHA-256 chống sửa xóa**, phân quyền **HS256 JWT / `X-API-Key` RBAC 4 vai trò**, chống nạp trùng **`Idempotency-Key`**, lưu trữ bền vững **SQLite WAL**, tự bảo vệ bằng **Rate Limiter (`HTTP 429`)** + **Circuit Breaker**, xuất **Hồ sơ STR NHNN**, **Prometheus `/metrics`**, **Swagger `/api/docs`**, và đóng gói **Docker + GitHub Actions CI (36/36 test pass)**.

---

## 2. Lộ Trình Đọc Hiểu Đề Xuất (5 Chương Khép Kín)

Hãy đọc đúng thứ tự từ Chương 1 đến Chương 5. Mỗi chương đều đi theo triết lý: **TẠI SAO cần có → ẨN DỤ đời thường → CÔNG THỨC / CƠ CHẾ → VÍ DỤ TÍNH TAY → ÁNH XẠ ĐÚNG TÊN FILE & HÀM TRONG CODE**.

| Thứ tự | Tài liệu | Bạn sẽ nắm chắc điều gì sau khi đọc? | Thời gian đọc |
| :---: | :--- | :--- | :---: |
| **0** | **[`README.md`](README.md)** *(bạn đang ở đây)* | Bức tranh 60 giây + Từ điển 28 thuật ngữ bình dân (Nghiệp vụ, Đồ thị, Mật mã, Production) | ~10 phút |
| **1** | **[`01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md`](01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md)** | Đường đi của đồng tiền VietQR/NAPAS 24/7, SLA 100ms, 3 giai đoạn rửa tiền, QĐ 2345, lỗ hổng Smurfing, sự bùng nổ SQL `SELF-JOIN`, NĐ 13, Luật PCRT 14/2022, NĐ 53 | ~25 phút |
| **2** | **[`02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md`](02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md)** | Tư duy Đồ thị thời gian, 4 thuật toán lõi (Smurfing 2-hop, Tarjan SCC lặp, Drain Velocity `bisect_left` + Whitelist Guard, Composite Score + `IsolationForest`) với **ví dụ tính tay khớp 100% số chạy thật** | ~35 phút |
| **3** | **[`03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md`](03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md)** | Toàn bộ 12 lớp giáp Production v4.0: AES-256-GCM + AAD, Salted HMAC-SHA256, SHA-256 Audit Chain, SQLite WAL, Idempotency, HS256 JWT RBAC, RLock, Compaction, Rate Limit, Circuit Breaker, Docker & CI | ~35 phút |
| **4** | **[`04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md`](04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md)** | Bản đồ phụ thuộc module + **giải phẫu từng file, từng class, từng hàm** từ `graphshield/*`, `app.py`, `wsgi.py`, `templates/index.html` (`LocalEngine` & Zero-Jitter), `benchmarks/` tới đủ **36 test cases** | ~45 phút |
| **5** | **[`05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md`](05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md)** | Truy vết từng miligiây **3 luồng bấm nút End-to-End** trên Web + **15 câu hỏi-đáp phản biện Hội đồng** (kèm chỉ đúng file/dòng code) + **Checklist 5 phút trước giờ thuyết trình** | ~25 phút |

---

## 3. Bản Đồ Nhanh Toàn Bộ Thư Mục Dự Án

```text
GraphShield/
├── app.py                              # Flask Application Factory (create_app) & toàn bộ REST API v1
├── wsgi.py                             # Bộ chạy Production WSGI (Waitress / Threaded Werkzeug + Graceful Shutdown)
├── index.html                          # Bản giao diện tĩnh cho GitHub Pages (đồng bộ 100% với templates/index.html)
├── templates/index.html                # Giao diện SOC Dashboard Zero-Jitter (Vis.js + Dual-Runtime API/LocalEngine)
├── graphshield/                        # Gói lõi nghiệp vụ & bảo mật (12 module sạch sẽ, tách trách nhiệm)
│   ├── config.py                       # Cấu hình 12-Factor đọc từ biến môi trường (.env)
│   ├── models.py                       # 4 Dataclass nền tảng: AccountNode, TransactionEdge, RiskBreakdown, AlertEvent
│   ├── schemas.py                      # Bộ kiểm định dữ liệu Pydantic v2 & chuẩn lỗi RFC 7807
│   ├── engine.py                       # Trái tim xử lý: TemporalTransactionGraph + 4 thuật toán + IsolationForest + Freeze
│   ├── storage.py                      # SQLite WAL bền vững (5 bảng) + Sổ cái kiểm toán chuỗi băm SHA-256
│   ├── privacy.py                      # Kho riêng tư AES-256-GCM + Salted HMAC-SHA256 + IdempotencyStore bền vững
│   ├── security.py                     # HS256 JWT (tự hiện thực chuẩn), X-API-Key, Ma trận RBAC 4 vai trò, ký Webhook
│   ├── resilience.py                   # Rate Limiter (HTTP 429), Circuit Breaker (SLA 100ms), Prometheus MetricsRegistry
│   ├── openapi.py                      # Đặc tả OpenAPI 3.1.0 & giao diện Swagger UI (/api/docs)
│   ├── logging_utils.py                # Ghi log JSON chuẩn ELK/Datadog kèm mã truy vết X-Request-ID
│   ├── scenarios.py                    # 4 kịch bản demo xác định (normal, smurfing, circular, merchant_whitelist)
│   └── dataset.py                      # Bộ sinh dữ liệu thực nghiệm 5.000 giao dịch VietQR/NAPAS (seed=2345)
├── benchmarks/
│   ├── benchmark_graph_vs_sql.py       # Thực nghiệm đối chứng SQL RDBMS Self-JOIN vs GraphShield (5.000 GD)
│   └── benchmark_results.json          # Kết quả đo thực tế tái lập (7.7x nhanh hơn, F1=100%, Merchant FPR=0%)
├── tests/
│   ├── test_graphshield.py             # 18 bài test lõi thuật toán, Privacy Vault, Idempotency & REST API
│   └── test_production_hardening.py    # 18 bài test Production (AES-GCM tamper, Audit Chain, 2500-hop, 16-thread, RBAC...)
├── docs/
│   ├── handbook/                       # BỘ TÀI LIỆU HỌC HIỂU TỪ SỐ 0 NÀY (README + 5 Chương)
│   ├── GraphShield_Technical_Handbook.docx   # Bản sách Word (.docx) tổng hợp từ 5 chương
│   ├── GraphShield_Final_Project_Report.docx # Báo cáo cuối kỳ nộp giảng viên
│   ├── GraphShield_Final_Presentation.pptx   # Slide thuyết trình bảo vệ
│   └── diagrams/                       # 5 biểu đồ kỹ thuật 220 DPI (Kiến trúc, Luồng nghiệp vụ, Latency, Accuracy, Risk)
├── Dockerfile & docker-compose.yml     # Đóng gói container non-root Gunicorn + Prometheus
├── deploy/prometheus.yml               # Cấu hình Prometheus cào /metrics mỗi 15 giây
└── .github/workflows/ci.yml            # CI tự động chạy 36 tests + kiểm tra parity UI + tái lập benchmark
```

---

## 4. Từ Điển 28 Thuật Ngữ Bình Dân (Tra Nhanh Khi Gặp Từ Lạ)

### A. Nhóm Nghiệp Vụ Ngân Hàng & Pháp Lý Việt Nam

| Thuật ngữ | Giải thích bình dân (không cần biết trước) | Ví dụ đời thường | Nằm ở đâu trong code? |
| :--- | :--- | :--- | :--- |
| **AML (Anti-Money Laundering)** | Phòng, chống rửa tiền — tập hợp quy trình và công nghệ ngăn tiền bẩn (từ lừa đảo, cờ bạc, ma túy) biến thành tiền sạch. | Máy soi hành lý X-quang ở sân bay nhưng dùng để soi dòng tiền chảy trong ngân hàng. | Toàn bộ `graphshield/engine.py` |
| **Core Banking** | Hệ thống sổ cái trung tâm của ngân hàng, quản lý số dư tài khoản và ghi nhận mọi giao dịch cộng/trừ tiền. | Cuốn sổ cái tổng ở két sắt trụ sở chính mà mọi quầy giao dịch đều phải hỏi trước khi chi tiền. | Giả lập qua `AccountNode.balance` & `app.py` |
| **NAPAS 24/7 & VietQR** | Hạ tầng chuyển mạch quốc gia giúp chuyển tiền liên ngân hàng (VCB sang MB, TCB...) nhận ngay trong 1–2 giây kể cả nửa đêm. | Đường cao tốc nối thông 40+ ngân hàng Việt Nam; mã VietQR là biển số xe quét tự động. | `TransactionEdge.channel` (`VietQR`, `NAPAS247`) |
| **SLA 100 ms** | *Service Level Agreement* — cam kết thời gian phản hồi tối đa `0.1 giây` cho hệ thống chấm điểm gian lận để không làm đơ app ngân hàng. | Trạm thu phí không dừng ETC chỉ được mất 0.1 giây để mở barie, chậm hơn là kẹt xe cả tuyến. | `GraphShieldConfig.sla_budget_ms = 100.0` |
| **QĐ 2345/QĐ-NHNN** | Quy định của Ngân hàng Nhà nước (hiệu lực 01/07/2024): chuyển > `10 triệu/lần` hoặc > `20 triệu/ngày` phải quét mặt khớp CCCD gắn chip C06. | Khóa nhận diện khuôn mặt chỉ bật lên khi bạn mở cửa két sắt lấy trên 10 triệu. | `QD2345_SINGLE_THRESHOLD = 10_000_000.0` trong `engine.py` |
| **Smurfing (Chia nhỏ giao dịch)** | Thủ đoạn xé nhỏ 1 khoản tiền lớn (vd 38 triệu) thành nhiều lệnh dưới ngưỡng báo động (`9.2–9.8 triệu`) để né kiểm tra sinh trắc học. | Đi qua hải quan miễn thuế dưới 10 triệu nên thuê 4 người mỗi người xách hộ 9.5 triệu. | `detect_smurfing_fanout_fanin()` trong `engine.py` |
| **Mule Account (Tài khoản rác / La chở tiền)** | Tài khoản ngân hàng thuê/mua lại của sinh viên, người lao động (thường mới mở `< 14 ngày`, chưa xác thực chip) dùng để trung chuyển tiền bẩn rồi vứt bỏ. | Những chiếc "xe ôm" trung gian chỉ nhận bọc tiền rồi đưa ngay cho trùm đứng góc phố. | `role="mule"`, `account_age_days < 15` |
| **eKYC & `VERIFIED_CHIP`** | Định danh khách hàng điện tử; `VERIFIED_CHIP` là đã quét chip NFC trên CCCD đối khớp với dữ liệu Bộ Công an (C06). | Thẻ căn cước có dấu mộc đỏ xác nhận người thật, khác với nick ảo `UNVERIFIED` / `FAKE_ID`. | `AccountNode.kyc_status` trong `models.py` |
| **Merchant Whitelist** | Danh sách bảo vệ các doanh nghiệp bán lẻ chính thống (`ENTERPRISE`, có mã số thuế, hoạt động `>= 180 ngày` như Highlands Coffee, WinMart+) để không bao giờ bị khóa oan. | Thẻ ưu tiên miễn kiểm tra hành lý cồng kềnh cho xe giao hàng chính hãng có giấy phép kinh doanh. | `_is_protected_merchant()` trong `engine.py` |
| **STR (Suspicious Transaction Report)** | Báo cáo Giao dịch Đáng ngờ nộp lên Cục Phòng, chống rửa tiền (NHNN) theo Luật 14/2022/QH15 khi phát hiện dấu hiệu rửa tiền. | Hồ sơ tố giác tội phạm tài chính đầy đủ bằng chứng (sơ đồ dòng tiền, chữ ký kiểm toán). | `GET /api/v1/compliance/str-report` trong `app.py` |
| **Nghị định 13/2023/NĐ-CP** | Luật bảo vệ dữ liệu cá nhân (PII) tại Việt Nam — nghiêm cấm để lộ tên thật, số tài khoản khách hàng bừa bãi cho nhân viên không có thẩm quyền. | Che biển số xe và làm mờ mặt người dân trên màn hình camera giám sát chung; chỉ công an có lệnh mới được mở bản gốc. | `PrivacyVault` trong `graphshield/privacy.py` |

### B. Nhóm Toán Học, Đồ Thị & Học Máy

| Thuật ngữ | Giải thích bình dân | Ví dụ đời thường | Nằm ở đâu trong code? |
| :--- | :--- | :--- | :--- |
| **Temporal Directed Multi-Graph** | Đồ thị có hướng (mũi tên đi từ người gửi → người nhận), cho phép nhiều giao dịch giữa cùng 2 người, mỗi giao dịch gắn một mốc thời gian. | Bản đồ luồng chuyển tiền trong đó mỗi mũi tên ghi rõ "Ai gửi Ai, bao nhiêu tiền, lúc mấy giờ mấy giây". | `TemporalTransactionGraph` trong `engine.py` |
| **Sliding Time Window (Cửa sổ trượt 300s)** | Chỉ giữ và phân tích các giao dịch xảy ra trong **5 phút gần nhất** (300 giây), tự động bỏ qua giao dịch cũ. | Kính lúp chỉ soi 5 phút mới nhất trên băng chuyền — vừa cực nhanh vừa bắt đúng tốc độ rút tiền của tội phạm. | `_get_active_edges()` trong `engine.py` |
| **Fan-out → Fan-in** | Mô hình hình thoi: 1 nguồn tỏa ra nhiều nhánh trung gian (Fan-out) rồi các nhánh đó lại chụm hết về 1 đích (Fan-in). | Nước từ 1 bể (`VICTIM`) chia qua 4 ống nhỏ (`MULE_1..4`) rồi đổ dồn vào 1 bồn chứa lớn (`MASTER_ATM`). | `detect_smurfing_fanout_fanin()` |
| **Flow Conservation (Bảo toàn dòng tiền)** | Tỷ lệ `Tổng tiền gom vào Trùm / Tổng tiền nạn nhân gửi ra`. Nếu đạt `80%–105%`, chứng tỏ tiền chỉ đi qua trung gian chứ không phải mua bán tiêu dùng thật. | Gửi đi 38.1 triệu mà gom về 37.9 triệu (99.48%) → không ai mua hàng mà chuyển nguyên cục tiền đi tiếp như vậy. | `conservation = sum_fanin / sum_fanout` (`engine.py:313`) |
| **Tarjan's SCC (`O(\|V\|+\|E\|)`)** | Thuật toán tìm **Thành phần Liên thông Mạnh** — tức những nhóm tài khoản có thể đi vòng tròn quay lại chính mình — chỉ cần duyệt đúng **1 lượt** trên đồ thị. | Đi dọc các con phố một chiều trong thành phố và đánh dấu những vòng xuyến nơi bạn đi mãi lại quay về điểm xuất phát. | `detect_tarjan_cycles()` (`engine.py:373–525`) |
| **Holding Time (`Ht`) & Drain Rate (`Dr`)** | `Ht`: số giây tiền "đậu" trong tài khoản trước khi bị chuyển tiếp. `Dr = Tiền ra / Tiền vào`: tỷ lệ rút ruột số dư. | Tài khoản thật nhận lương giữ nhiều ngày (`Ht` lớn). Tài khoản rác nhận 9.5tr rồi 62 giây sau xả ngay 9.45tr (`Dr = 99.5%`). | `compute_drain_velocity()` (`engine.py:530–587`) |
| **IsolationForest (Rừng Cô Lập)** | Thuật toán Học máy không giám sát: tự học hành vi của người bình thường rồi đo xem một tài khoản mới có "lạc loài" đến mức dễ bị tách riêng ra khỏi đám đông không. | Trong một lớp học ai cũng mặc đồng phục trắng, 1 người mặc áo đỏ rực sẽ bị nhận ra chỉ sau 1–2 câu hỏi phân loại. | `_get_shared_ml_model()` & `evaluate_all_risks()` (`engine.py:41–86, 623–651`) |
| **FPR (False Positive Rate — Tỷ lệ chặn nhầm)** | Tỷ lệ người tốt / cửa hàng hợp lệ bị hệ thống báo oan là lừa đảo. Trong ngân hàng, chặn nhầm khách VIP hoặc Highlands Coffee là thảm họa. | Còi báo trộm kêu oan mỗi khi chủ nhà bước vào cửa. GraphShield đạt **0.0% FPR**. | `benchmarks/benchmark_graph_vs_sql.py` |

### C. Nhóm Mật Mã, Bảo Mật & Hạ Tầng Production

| Thuật ngữ | Giải thích bình dân | Ví dụ đời thường | Nằm ở đâu trong code? |
| :--- | :--- | :--- | :--- |
| **Salted HMAC-SHA256** | Hàm băm **1 chiều** có trộn "muối bí mật" (`salt`) để biến `MULE_1` thành mã ẩn danh `hash_a1b2c3d4e5f6`. Có mã băm cũng không thể dịch ngược ra tên thật. | Xay quả táo kèm gia vị bí mật thành sinh tố: 2 quả giống nhau cho ly sinh tố giống nhau (để nối cạnh đồ thị), nhưng không thể nặn lại thành quả táo. | `PrivacyVault.hash_identifier()` (`privacy.py:75–86`) |
| **AES-256-GCM + AAD** | Chuẩn mã hóa **2 chiều có xác thực** cấp quân sự/ngân hàng: vừa giấu kín dữ liệu trên ổ cứng, vừa gắn "niêm phong" (`GCM Tag` + `AAD`) để sửa 1 bit hay tráo 2 dòng DB là nổ lỗi `InvalidTag` ngay. | Két sắt có khóa mã 256-bit kèm tem niêm phong gắn chặt số seri của chính chủ nhân — ai cạy hoặc tráo két là vỡ tem ngay. | `PrivacyVault._encrypt_record()` / `_decrypt_record()` (`privacy.py:101–113`) |
| **SHA-256 Hash-Chained Audit Ledger** | Sổ nhật ký kiểm toán nối đuôi kiểu mini-blockchain: mỗi dòng log mới lấy mã băm của dòng trước làm đầu vào để tính mã băm của mình. | Đánh số trang nối liền bằng dấu giáp lai: xé hoặc sửa 1 con số ở trang 3 sẽ làm lệch dấu giáp lai từ trang 3 đến trang cuối. | `append_audit_event()` & `verify_audit_chain()` (`storage.py:137–284`) |
| **SQLite WAL (Write-Ahead Logging)** | Chế độ lưu đĩa của SQLite ghi thay đổi vào nhật ký riêng trước, cho phép nhiều luồng đọc đồng thời khi đang ghi và **không mất dữ liệu khi tắt nguồn đột ngột**. | Ghi đơn hàng vào sổ nháp trước rồi mới chép gọn vào sổ cái — mất điện giữa chừng bật lên vẫn còn nguyên. | `DurableStorage._init_schema()` (`storage.py:34–40`) |
| **Idempotency-Key** | Mã định danh duy nhất của mỗi yêu cầu gửi tiền, giúp máy chủ nhận ra các lần bấm gửi lại do mạng chập chờn và trả lại kết quả cũ thay vì trừ tiền 2 lần. | Số hóa đơn trên phiếu đặt món: phục vụ mang xuống bếp 2 tờ trùng số hóa đơn thì bếp chỉ nấu đúng 1 đĩa. | `IdempotencyStore` (`privacy.py:192–247`) & `app.py:488–500` |
| **HS256 JWT & RBAC** | `JWT`: thẻ ra vào điện tử có chữ ký số và hạn dùng (`exp`). `RBAC`: phân quyền theo vai trò (nhân viên trực SOC chỉ được xem ẩn danh, Trưởng phòng AML mới được giải mã PII). | Thẻ từ nhân viên văn phòng: thẻ Thực tập sinh không mở được cửa phòng két sắt của Giám đốc. | `graphshield/security.py` |
| **`threading.RLock`** | Khóa tái nhập đảm bảo khi 16 luồng xử lý giao dịch chạy song song, không bao giờ có chuyện 2 luồng đè nhau làm hỏng dữ liệu đồ thị trong RAM. | Chìa khóa phòng họp: mỗi thời điểm chỉ 1 người giữ chìa được sửa bảng trắng, người khác đợi xong mới vào. | `self._lock = threading.RLock()` (`engine.py:104`, `storage.py:27`) |
| **Rate Limiter (HTTP 429) & Circuit Breaker** | `Rate Limiter`: giới hạn số request/phút chống ngập lụt DDoS. `Circuit Breaker`: "cầu dao tự ngắt" khi bộ máy đồ thị gặp sự cố để Core Banking vẫn thông suốt không bị treo. | Van điều áp nước đầu nguồn (Rate Limiter) và Aptomat tổng chống cháy nhà (Circuit Breaker). | `graphshield/resilience.py` |
| **WSGI / Gunicorn / Waitress / Prometheus** | `WSGI (Gunicorn/Waitress)`: máy chủ web chuẩn production chịu tải đa luồng thay cho Flask dev server. `Prometheus`: hệ thống thu thập chỉ số sức khỏe (`/metrics`) vẽ biểu đồ giám sát 24/7. | Động cơ xe tải hạng nặng (Gunicorn) và bảng đồng hồ tap-lô đo tốc độ/nhiệt độ máy (Prometheus). | `wsgi.py`, `Dockerfile`, `docker-compose.yml` |

---

> 👉 **Bắt đầu ngay với [Chương 1: Nghiệp Vụ Ngân Hàng Số, Thủ Đoạn Rửa Tiền & Pháp Lý Việt Nam](01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md)**!
