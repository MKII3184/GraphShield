# Chương 5: Truy Vết Luồng Chạy End-to-End & Cẩm Nang Bảo Vệ Đồ Án

> **Mục tiêu Chương 5:** Kết nối toàn bộ kiến thức của 4 chương trước thành **phản xạ thực chiến**. Bạn sẽ theo dõi từng mili-giây khi bấm **3 nút quan trọng nhất** trên màn hình SOC Dashboard (từ JavaScript → HTTP → Flask → Engine/Vault/SQLite WAL → Vis.js), sau đó ôn nhanh **15 câu hỏi hóc búa nhất của Hội đồng bảo vệ** và **kịch bản demo 5 phút bất bại**.

---

## 5.1. Truy Vết End-to-End 3 Luồng Chạy Thực Tế

### Luồng 1: Tiêm Giao Dịch Sống `9.600.000 VND` & Kiểm Chứng Chống Trùng `Idempotency-Key`

*Tình huống:* Bạn mở Modal **"Tiêm Giao Dịch"**, chọn preset `VICTIM_HOA → MULE_5` (`9.600.000 VND`, `NAPAS247`, `UNVERIFIED`, tuổi `2 ngày`) và bấm **"Gửi Giao Dịch & Quét Đồ Thị"**.

1. **Frontend (`templates/index.html` — `submitLiveTransaction()`, `L1226–1263`):**
   - Thu thập JSON payload từ form, đọc `tx-idem-key` (ví dụ `IDEM-A8F2K9P1`), gắn 2 HTTP Header: `Authorization: Bearer <HS256_JWT>` và `Idempotency-Key: IDEM-A8F2K9P1`.
   - Gửi `POST /api/v1/transactions`.
2. **Hook trước request (`app.py` — `_before_request()`, `L295–319`):**
   - Gán mã truy vết `g.request_id` (12 ký tự hex) và bấm giờ `g.start_ts`.
   - Gọi `rate_limiter.allow(client_key)`: kiểm tra chưa vượt `600 req/phút` → cho đi tiếp.
3. **Xác thực & Phân quyền (`app.py` — `_authenticate("tx:ingest")`, `L143–185`):**
   - `resolve_principal()` giải mã chữ ký `HS256 JWT` bằng `hmac.compare_digest()` và kiểm tra hạn `exp`.
   - Kiểm tra `principal.has_permission("tx:ingest")`: cả `CORE_GATEWAY`, `SOC_ANALYST` và `AML_COMPLIANCE_OFFICER` đều có quyền (`NHNN_AUDITOR` sẽ bị chặn `403`!).
4. **Kiểm tra Chống Nạp Trùng (`app.py:488–500` → `privacy.py:214–230`):**
   - Gọi `idem_store.get("IDEM-A8F2K9P1")` (tìm trong RAM rồi đến bảng `idempotency_records` của SQLite WAL).
   - **Lần gửi 1:** Trả về `None` → đi tiếp bước 5.
   - **Nếu bấm gửi lần 2 cùng Key:** Trả ngay JSON cũ kèm `"idempotent_replay": true`, tăng `idempotency_hits`, ghi sự kiện `IDEMPOTENCY_DUPLICATE_BLOCKED` vào `audit_chain`, **KHÔNG tạo thêm cạnh nào**!
5. **Kiểm định Đầu vào Pydantic v2 (`app.py:502–514` → `schemas.py:12–39`):**
   - `TransactionIngestSchema.model_validate(raw)` kiểm tra regex mã tài khoản, `0 < amount <= 500 tỷ`, `source_id != target_id`. Sai lập tức trả `HTTP 422` chuẩn RFC 7807.
6. **Kiểm tra Cầu dao (`app.py:517–528` → `resilience.py:72–89`):**
   - `circuit_breaker.allow_request()` trả `True` vì đang ở trạng thái `CLOSED`.
7. **Nạp Cạnh & Quét Đồ Thị Trong Khóa Đa Luồng (`app.py:531–568` → `engine.py`):**
   - Nắm `with graph_engine._lock:` (`threading.RLock`).
   - Tự tạo đỉnh `MULE_5` bằng `get_or_create_node()` với tọa độ xoắn ốc tĩnh (không làm giật màn hình).
   - `graph_engine.add_transaction(edge, persist=True)`: nối cạnh vào `edges`, `out_adj`, `in_adj`, cập nhật số dư, ghi bền vững vào bảng `transactions_journal` (SQLite WAL), và kiểm tra dọn rác RAM nếu chạm ngưỡng.
   - `graph_engine.evaluate_all_risks()`: chạy liên hoàn 4 cơ chế (Smurfing → Tarjan lặp → Drain Velocity `bisect_left` → Composite Risk + `IsolationForest`) trong `~1–5 ms`!
   - Gọi `circuit_breaker.record_success()` và lưu phản hồi vào `idem_store.set(idem_key, response_payload)` (RAM + SQLite WAL).
8. **Hook sau request (`app.py:321–347`):**
   - Gắn `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, `X-RateLimit-*`, cập nhật Prometheus `metrics_reg`, ghi log JSON.
9. **Cập nhật UI (`templates/index.html` — `applyGraphState()`, `L912–941`):**
   - Đẩy đỉnh `MULE_5` và cạnh màu cam `9.600.000 đ` vào `nodesDataset` / `edgesDataset` của Vis.js (đứng im tuyệt đối nhờ `physics: { enabled: false }`), cập nhật độ trễ, danh sách cảnh báo, sổ kiểm toán và bật hộp Toast thông báo thành công!

---

### Luồng 2: Kiểm Chứng RBAC Nghị Định 13 — `SOC_ANALYST` (`403`) vs `AML_COMPLIANCE_OFFICER` (`200 AES-256-GCM`)

*Tình huống:* Bạn bật nút **"Ẩn danh NĐ 13: ON"** (tất cả tài khoản trên đồ thị đổi thành `hash_xxxxxxxxxxxx`), click vào nút `MULE_1`, rồi thử bấm **"Giải mã AES-256-GCM (RBAC)"** dưới 2 vai trò khác nhau.

1. **Khi chọn vai trò `SOC_ANALYST` trên thanh công cụ (`switchRbacRole('SOC_ANALYST')`):**
   - UI gọi `POST /api/v1/auth/session` nhận về JWT có claim `"role": "SOC_ANALYST"`, lưu vào `activeJwtToken`.
   - Khi bấm nút giải mã (`revealIdentityVault()`, `L1081–1112`), trình duyệt gửi `POST /api/v1/privacy/reveal` kèm header `Authorization: Bearer <SOC_JWT>` và body `{"account_id": "MULE_1"}`.
   - Ở `app.py:652–669`, server xác định `effective_role = "SOC_ANALYST"` (từ JWT — không thể giả mạo qua JSON!) rồi gọi `vault.authorize_reveal("MULE_1", officer_role="SOC_ANALYST")`.
   - Trong `privacy.py:160–168`: `"SOC_ANALYST"` không nằm trong `ALLOWED_REVEAL_ROLES` → **KHÔNG GIẢI MÃ**, tự động nối 1 mắt xích **`VAULT_REVEAL_DENIED`** vào `audit_chain` (SQLite WAL), tăng biến đếm Prometheus `graphshield_vault_reveals_total{status="denied"}`, trả **`HTTP 403 Forbidden`** chuẩn RFC 7807 (`error_code: "RBAC_VAULT_FORBIDDEN"`).
   - Giao diện bật Toast đỏ `"HTTP 403 — RBAC Chặn Giải Mã!"` và dòng log `VAULT_REVEAL_DENIED` hiện đỏ ngay trong tab Sổ Kiểm Toán!

2. **Khi chuyển sang vai trò `AML_COMPLIANCE_OFFICER`:**
   - UI đổi sang JWT mới có `"role": "AML_COMPLIANCE_OFFICER"` và gửi lại `POST /api/v1/privacy/reveal`.
   - Trong `privacy.py:170–183`: kiểm tra quyền hợp lệ → đọc `(nonce_b64, ciphertext_b64)` từ bảng `vault_records` → gọi `_decrypt_record()` giải mã **AES-256-GCM** kiểm chứng cả thẻ GCM Tag lẫn `AAD = pseudonym_id` → nối mắt xích **`VAULT_REVEAL_AUTHORIZED`** vào `audit_chain` → trả **`HTTP 200 OK`** cùng `cipher: "AES-256-GCM"` và hồ sơ thật (`MULE_1`, `Trần Văn X (Mule 1)`, `VIB`).
   - Giao diện cập nhật ngay tên thật kèm nhãn `(AES-256-GCM DECRYPTED)` và hiển thị mã băm chuỗi `prev_hash → entry_hash` mới nhất!

---

### Luồng 3: Phong Tỏa Khẩn Cấp Mạng Lưới & Ký Số Điện Mật NAPAS 24/7 (`POST /api/v1/freeze`)

*Tình huống:* Trong Kịch bản 2 (`smurfing`), bạn bấm nút đỏ **"Phong Tỏa Ổ Tội Phạm"** (`autoFreezeMules()`, `L1148–1161`).

1. Frontend gửi `POST /api/v1/freeze` với `{"mode": "auto_ring", "masked": isPrivacyMasked}` kèm JWT.
2. `app.py:601–635` xác thực quyền `account:freeze` (`NHNN_AUDITOR` và `CORE_GATEWAY` bị chặn `403`; `SOC_ANALYST` và `AML_COMPLIANCE_OFFICER` được phép), kiểm định qua `FreezeRequestSchema`.
3. `engine.freeze_accounts(mode="auto_ring")` (`engine.py:905–1013`):
   - Duyệt toàn bộ `risk_scores`: chỉ chọn nút có `decision == "BLOCK_AND_FREEZE"` **VÀ** `not _is_protected_merchant(node)`.
   - Kết quả: Chuyển `status = "FROZEN"` cho đúng **5 tài khoản** (`MULE_1`, `MULE_2`, `MULE_3`, `MULE_4`, `MASTER_ATM`). **Tuyệt đối giữ nguyên `VICTIM_HOA` ở trạng thái `ACTIVE` (`PROTECTIVE_HOLD`)!**
   - Tính tổng tài sản bảo toàn: `38.100.000 VND`.
   - Sinh mã điện mật `NAPAS-FRZ-<8HEX>`, đóng gói 3 tín hiệu can thiệp song song, chuẩn hóa JSON (`sort_keys=True`) rồi ký **`signature_sha256`** bằng `HMAC-SHA256(NAPAS_WEBHOOK_SECRET)`.
   - Lưu biên bản vào bảng `freeze_dispatches`, nối mắt xích `AUTO_FREEZE_DISPATCHED` vào `audit_chain`, và chèn cảnh báo `SYSTEM_FREEZE` lên đầu bảng Cảnh báo.
4. Frontend tô xám cả 5 nút bị khóa kèm tiền tố `[ĐÃ KHÓA]`, cập nhật ô **"Tài sản đã bảo toàn"** lên `38.100.000 đ` và bật Modal **"Biên Bản Điện Mật NAPAS 24/7 (Ký số HMAC-SHA256)"** hiển thị đủ mã điện mật + chữ ký 64 ký tự hex!

---

## 5.2. Bộ 15 Câu Hỏi – Đáp Phản Biện Hội Đồng (Oral Defense Cheat Sheet)

> **Mẹo trả lời đạt điểm tuyệt đối:** Luôn trả lời theo cấu trúc **3 câu gọn gàng**: *(1) Kết luận thẳng vào trọng tâm → (2) Giải thích cơ chế / con số thực nghiệm → (3) Chỉ đúng tên file & hàm trong code đã làm thật*.

### Nhóm 1: Nghiệp Vụ Ngân Hàng & Pháp Lý Việt Nam

**Q1. Đã có Quyết định 2345/QĐ-NHNN bắt quét khuôn mặt trên 10 triệu rồi, dự án của em giải quyết vấn đề mới gì?**
> **Trả lời:** QĐ 2345 chặn rất tốt giao dịch đơn lẻ > 10 triệu, nhưng tội phạm lập tức chuyển sang **Smurfing** — băm nhỏ tiền thành nhiều lệnh `8.5–9.9 triệu` qua tài khoản rác (Mule) mới mở `< 14 ngày` để né ngưỡng 10 triệu, hoặc lừa chính nạn nhân tự quét mặt (*Social Engineering*). GraphShield không thay thế QĐ 2345 mà là **lớp bảo vệ bổ sung cấp mạng lưới (Graph Layer)** đứng trước Core Banking để tóm cả ổ Smurfing và Rửa tiền vòng tròn trong ~12 ms trước khi tiền bị rút khỏi ATM. *(Code: `graphshield/engine.py`, hằng số `QD2345_STRUCTURING_LOW = 7_000_000`, `detect_smurfing_fanout_fanin()`).*

**Q2. Nếu nạn nhân bị lừa chuyển 4 lệnh 9.5 triệu, hệ thống em có khóa luôn tài khoản nạn nhân chung với tội phạm không?**
> **Trả lời:** Không ạ! Đó là điểm khác biệt nhân văn của GraphShield. Trong `detect_smurfing_fanout_fanin()`, hệ thống phân tách rõ 3 vai: `smurf_victims`, `smurf_mules` và `smurf_bosses`. `VICTIM_HOA` chỉ nhận quyết định **`PROTECTIVE_HOLD`** (tạm giữ bảo vệ và gọi xác nhận, vẫn giữ `status="ACTIVE"`), còn lệnh phong tỏa `BLOCK_AND_FREEZE` chỉ khóa đúng 4 tài khoản rác và `MASTER_ATM`. *(Kiểm chứng bởi test `test_auto_freeze_ring_protects_victim_and_freezes_mules` trong `tests/test_graphshield.py:126`).*

**Q3. Quán cà phê như Highlands Coffee buổi sáng cũng nhận hàng chục giao dịch VietQR liên tiếp giống tài khoản trùm gom tiền — làm sao hệ thống không chặn nhầm?**
> **Trả lời:** Chúng em kết hợp **3 chốt chặn**: (1) **Động học dòng tiền**: Highlands Coffee nhận nhiều nhưng không chuyển xả đi ngay nên **`Drain Rate = 0%`** (khác với Mule xả `99.5%` trong `62s`), (2) **Lá chắn Merchant Whitelist (`_is_protected_merchant`)**: kiểm tra `is_whitelisted_merchant` hoặc `kyc_status == "ENTERPRISE"` và `account_age_days >= 180` có mã số thuế, (3) chặn trần điểm rủi ro tối đa `12/100` → `ALLOW`. Kết quả thực nghiệm trên 5.000 giao dịch với 10 chuỗi bán lẻ đạt **`0.0%` Merchant False Positive Rate** (`0/10` bị chặn nhầm). *(Code: `engine.py:264, 752`; Kịch bản 4 `merchant_whitelist`).*

### Nhóm 2: Thuật Toán Đồ Thị & Học Máy

**Q4. Tại sao phải dùng Đồ thị trong RAM thay vì viết câu lệnh SQL `JOIN` trên cơ sở dữ liệu ngân hàng có sẵn?**
> **Trả lời:** Vì truy vấn `k`-tầng trong SQL cần `SELF-JOIN` có độ phức tạp tăng theo hàm mũ `O(|E| · d̄^(k-1))`. Trong thực nghiệm đối chứng trực tiếp trên cùng 5.000 giao dịch có đánh B-Tree Index (`benchmarks/benchmark_graph_vs_sql.py`), SQL 5-Hop vọt lên **`94.64 ms`** (sát trần vỡ SLA 100 ms của Core Banking), trong khi GraphShield dùng danh sách kề trong RAM và Tarjan `O(|V| + |E|)` chỉ tốn **`12.22 ms`** — **nhanh gấp 7.7 lần**!

**Q5. Thuật toán Tarjan phát hiện rửa tiền vòng tròn chạy thế nào? Nếu tội phạm tạo vòng tròn sâu 2.000 bước thì Python có bị tràn stack không?**
> **Trả lời:** Tarjan tìm Thành phần Liên thông Mạnh (SCC) chỉ trong 1 lượt duyệt `O(|V| + |E|)` nhờ 2 nhãn `indices[v]` và `lowlink[v]`, rồi lọc những vòng có `value_retention >= 80%` để không báo nhầm bạn bè chuyển qua lại. Đặc biệt ở bản Production v4.0, chúng em đã viết lại Tarjan theo dạng **vòng lặp dùng ngăn xếp tường minh (`call_stack`) thay vì đệ quy** nên miễn nhiễm hoàn toàn lỗi `RecursionError` của Python (mặc định 1.000 tầng). Chúng em có hẳn bài test chứng minh trên chu trình **2.500 đỉnh** chạy thành công (`test_iterative_tarjan_handles_2500_deep_cycle_without_recursion_error`). *(Code: `engine.py:373–525`).*

**Q6. Tại sao em dùng công thức trọng số `40-25-20-15` kết hợp `IsolationForest` mà không dùng Deep Learning (như GNN) cho "xịn"?**
> **Trả lời:** Trong nghiệp vụ ngân hàng chịu sự giám sát của NHNN, tính **Minh bạch và Giải thích được (Explainable AI)** là bắt buộc: khi khóa tài khoản khách hàng, hệ thống phải chỉ ra chính xác bao nhiêu điểm do mẫu hình (`40%`), bao nhiêu do KYC (`25%`), bao nhiêu do tốc độ xả tiền (`20%`) và độ trung tâm (`15%`), kèm danh sách mã lý do `reasons`. Bên cạnh đó, `IsolationForest` (80 cây, 7 đặc trưng) bổ sung khả năng phát hiện bất thường không giám sát (cộng hưởng `+4` điểm khi `ml_anomaly_prob >= 0.70`) mà vẫn đảm bảo độ trễ dưới 30 ms và chạy 100% On-Premise không cần GPU đắt đỏ. *(Code: `engine.py:41–86, 623–782`).*

**Q7. Trong `compute_drain_velocity`, em đã tối ưu cách tính `Holding Time` như thế nào?**
> **Trả lời:** Thay vì duyệt lồng 2 vòng lặp `O(d_in · d_out)` rất chậm với tài khoản nhiều giao dịch, chúng em sắp xếp mảng thời gian chuyển ra `out_ts` một lần rồi dùng tìm kiếm nhị phân **`bisect.bisect_left(out_ts, e_in.timestamp)`**, hạ độ phức tạp xuống **`O(d_in log d_out)`**. *(Code: `engine.py:555–563`).*

### Nhóm 3: Mật Mã, Quyền Riêng Tư (Nghị Định 13) & Chống Giả Mạo

**Q8. Hệ thống em tuân thủ Nghị định 13/2023/NĐ-CP thế nào? Nếu hacker trộm được file database `.db` thì có đọc được tên khách hàng không?**
> **Trả lời:** Tuyệt đối không đọc được ạ! GraphShield tách bạch 2 lớp: trên màn hình SOC dùng băm 1 chiều **Salted HMAC-SHA256** (`hash_xxxxxxxxxxxx`) để phân tích mà không lộ tên; còn dữ liệu gốc lưu trong bảng `vault_records` được mã hóa bằng **AES-256-GCM** (khóa 256-bit dẫn xuất qua `PBKDF2-HMAC-SHA256` 100.000 vòng, `nonce` 96-bit ngẫu nhiên và ràng buộc `AAD = pseudonym_id`). Mở thẳng file `.db` trên đĩa chứa **0 byte chữ rõ**; nếu kẻ tấn công sửa 1 bit hay tráo 2 dòng bản ghi, `AESGCM` lập tức ném lỗi **`InvalidTag`**. *(Code: `graphshield/privacy.py`; test #19 và #35).*

**Q9. Nếu nhân viên nội bộ có quyền truy cập SQLite lén sửa hoặc xóa nhật ký kiểm toán (audit log) để che giấu hành vi xem trộm PII thì sao?**
> **Trả lời:** Sẽ bị bắt quả tang ngay lập tức! Bảng `audit_chain` của GraphShield liên kết theo cơ chế **SHA-256 Hash Chain**: `entry_hash` của dòng hiện tại được tính từ `prev_hash` của dòng liền trước nối tiếp từ `GENESIS_HASH` (`64` số 0). Khi Thanh tra NHNN gọi `GET /api/v1/audit/verify`, hệ thống tính lại toàn bộ chuỗi và chỉ đích danh bản ghi bị sửa (`valid: false, broken_at_seq: 3, reason: "ENTRY_HASH_TAMPERED"`). *(Code: `graphshield/storage.py:137–284`; test #20).*

**Q10. Làm sao ngăn nhân viên trực SOC (`SOC_ANALYST`) tự sửa JSON request giả làm Trưởng phòng AML để giải mã danh tính khách hàng?**
> **Trả lời:** Trong `app.py:652–658`, hệ thống xác thực bằng chữ ký mật mã **HS256 JWT** (hoặc `X-API-Key`) ở HTTP Header — vai trò trích xuất từ chữ ký JWT **luôn ghi đè** mọi tham số trong JSON body. Khi `SOC_ANALYST` gọi `/api/v1/privacy/reveal`, server trả **`HTTP 403 RBAC_VAULT_FORBIDDEN`** và ghi luôn dấu vết vi phạm `VAULT_REVEAL_DENIED` vào chuỗi kiểm toán SHA-256!

### Nhóm 4: Hiệu Năng, Đa Luồng & Vận Hành Production

**Q11. Giữ đồ thị trong RAM chạy 24/7 thì vài ngày sau có bị tràn bộ nhớ (OOM) không? Nếu mất điện khởi động lại thì sao?**
> **Trả lời:** Chúng em xử lý cả hai: (1) Chống tràn RAM bằng **`compact_expired_edges()`** (`engine.py:181–204`) — tự động dọn các cạnh cũ quá `max_retained_window_sec = 3600s` và áp trần cứng `max_edges_in_memory = 50.000` cạnh, giữ mức sử dụng RAM luôn cố định; (2) Chống mất dữ liệu bằng **`DurableStorage` dùng SQLite chế độ WAL** (`storage.py`), nên toàn bộ Vault mã hóa, chuỗi kiểm toán SHA-256, khóa chống trùng Idempotency, điện mật phong tỏa và nhật ký giao dịch đều sống sót nguyên vẹn qua lần khởi động lại (kiểm chứng bởi test #21).

**Q12. Nếu 16 luồng gửi giao dịch đồng thời hoặc mạng chập chờn gửi trùng 1 giao dịch 2 lần thì xử lý ra sao?**
> **Trả lời:** Mọi thao tác đọc/ghi trên `TemporalTransactionGraph`, `DurableStorage`, `PrivacyVault` và `IdempotencyStore` đều được bảo vệ bởi **`threading.RLock()`** (kiểm chứng bằng stress test 16 luồng đồng thời nạp 320 giao dịch không một lỗi nào — test #24). Với retry do mạng chập chờn, `IdempotencyStore` 2 tầng (RAM + SQLite WAL) bắt trùng qua header **`Idempotency-Key`**, chặn nạp đúp cạnh và trả lại kết quả cũ với cờ `idempotent_replay: true`.

**Q13. Nếu một ngày bộ máy đồ thị bị lỗi nội bộ, toàn bộ hệ thống chuyển tiền của ngân hàng có bị treo chết theo không?**
> **Trả lời:** Không ạ! GraphShield cài sẵn **Circuit Breaker (`CLOSED → OPEN → HALF_OPEN`)** trong `graphshield/resilience.py`. Sau 5 lỗi liên tiếp, cầu dao tự ngắt sang `OPEN`: giao dịch dưới 10 triệu được **Fail-Open (`ALLOW`)** để người dân thanh toán bình thường, giao dịch từ 10 triệu trở lên chuyển sang **Fail-Safe (`CHALLENGE_BIOMETRIC`)** đúng tinh thần QĐ 2345, đồng thời `/readyz` trả `HTTP 503` báo cho Kubernetes điều phối tải sang pod khác!

**Q14. Làm sao NAPAS / Core Banking tin tưởng rằng lệnh phong tỏa tài khoản nhận được đúng là do GraphShield gửi chứ không phải hacker giả mạo?**
> **Trả lời:** Mỗi biên bản phong tỏa `NAPAS-FRZ-*` đều được chuẩn hóa JSON (`sort_keys=True`) và ký số bằng **`HMAC-SHA256`** dùng khóa chia sẻ `NAPAS_WEBHOOK_SECRET` (trường `signature_sha256` trong `engine.py:901–966`). Đầu nhận chỉ cần gọi `verify_webhook_signature()` (so sánh thời gian hằng số `hmac.compare_digest`) để xác thực tính toàn vẹn và chống giả mạo.

### Nhóm 5: Câu Hỏi Kỹ Thuật Về Mã Nguồn & Kiểm Thử

**Q15. Nếu thầy muốn xem trực tiếp bằng chứng hệ thống đạt chuẩn Production chứ không chỉ nói miệng trên slide, em cho thầy xem gì?**
> **Trả lời:** Em có thể chứng minh ngay trong 60 giây bằng **4 bằng chứng sống**:
> 1. Chạy `python -X utf8 -m pytest -v` → **36/36 test pass** (gồm cả test sửa 1 bit AES-GCM, nội gián sửa SQLite Audit Chain, chu trình 2.500 tầng, 16 luồng song song, Rate Limit 429, RBAC 401/403/200).
> 2. Mở trực tiếp **Swagger OpenAPI 3.1 (`/api/docs`)**, **Prometheus `/metrics`** và **Readiness Probe (`/readyz`)** trên server `python wsgi.py`.
> 3. Chỉ **GitHub Actions CI badge xanh** trên repo `MKII3184/GraphShield` chạy tự động trên Python 3.11 & 3.12.
> 4. Bấm tương tác trực tiếp trên **SOC Dashboard** (cả localhost lẫn link GitHub Pages không cần cài đặt).

---

## 5.3. Checklist 5 Phút Trước Giờ Thuyết Trình & Kịch Bản Demo Bất Bại

### Các lệnh chuẩn bị nhanh (Windows PowerShell)
```powershell
cd "c:\Users\24110\OneDrive\Desktop\Công nghệ tài chính và ứng dụng\GraphShield"

# 1. Xác nhận 36/36 bài kiểm thử tự động đều PASS (xanh sạch)
python -X utf8 -m pytest -v

# 2. Khởi chạy Production WSGI Server (không có cảnh báo dev server)
python wsgi.py
```
Mở sẵn 3 tab trình duyệt:
- Tab 1: `http://127.0.0.1:5000` *(SOC Dashboard — kiểm tra góc trên hiện huy hiệu xanh `LIVE PYTHON PROD`)*
- Tab 2: `http://127.0.0.1:5000/api/docs` *(Swagger OpenAPI 3.1)*
- Tab 3: `http://127.0.0.1:5000/metrics` *(Prometheus Metrics)*
- *(Dự phòng nếu mạng trường chặn hoặc lỗi máy: mở thẳng **`https://mkii3184.github.io/GraphShield/`** — `LocalEngine` chạy mượt 100% không cần server!)*

### Kịch Bản Demo 6 Bước Trong Đúng 3 Phút (Gây Ấn Tượng Mạnh Nhất)
1. **Bước 1 (Kịch bản 2 — Smurfing mặc định):** Chỉ vào đồ thị hình thoi tĩnh siêu nét: `VICTIM_HOA` (xanh dương — `45/100 PROTECTIVE_HOLD`) → 4 `MULE` (đỏ — `94/100`) → `MASTER_ATM` (tím hình thoi — `99/100`). Click vào `MULE_1` chỉ rõ 4 thanh điểm thành phần (`40 + 25 + 20 + 8.9 = 94`) và `Drain Rate = 99.5%`, `Holding Time = 62s`.
2. **Bước 2 (Kịch bản 3 — Rửa tiền vòng tròn & Kịch bản 4 — Chống chặn nhầm):** Bấm sang **Kịch bản 3** cho thấy Tarjan bắt gọn vòng 4 ngân hàng (`248M → 240M`, hao hụt `3.23%`), rồi bấm sang **Kịch bản 4** chứng minh **Highlands Coffee** nhận 8 giao dịch (có đơn `9.5M`) nhưng điểm chỉ **`5/100 ALLOW`** nhờ Merchant Whitelist & `Drain Rate = 0%`.
3. **Bước 3 (Bật Nghị định 13 & Demo RBAC 403 vs 200):** Quay lại **Kịch bản 2**, bật **"Ẩn danh NĐ 13: ON"** → toàn bộ đồ thị đổi thành `hash_...`. Đổi dropdown vai trò sang **`SOC_ANALYST`**, click `MULE_1` → bấm Giải mã → **bị chặn đỏ `HTTP 403`**! Đổi lại sang **`AML_COMPLIANCE_OFFICER`** → bấm Giải mã → **mở khóa thành công `AES-256-GCM DECRYPTED`**!
4. **Bước 4 (Kiểm chứng Chuỗi Băm SHA-256):** Mở tab **Sổ Kiểm Toán**, chỉ 2 dòng `VAULT_REVEAL_DENIED` và `VAULT_REVEAL_AUTHORIZED` nối đuôi `prev_hash → entry_hash`, bấm **"Xác Thực Chuỗi SHA-256"** → hiện banner xanh **`✓ CHUỖI NGUYÊN VẸN (VALID)`**.
5. **Bước 5 (Phong Tỏa Khẩn Cấp & Xuất STR NHNN):** Bấm nút đỏ **"Phong Tỏa Ổ Tội Phạm"** → hiện Modal **Biên bản điện mật NAPAS 24/7** có chữ ký `signature_sha256`, khóa đúng 5 tài khoản tội phạm, bảo toàn `38.100.000 đ`, giữ nguyên nạn nhân `VICTIM_HOA`! Bấm **"Xuất STR"** tải xuống file `STR-VN-*.json`.
6. **Bước 6 (Chốt hạ Thực nghiệm Benchmark):** Bấm nút **"Benchmark 5K GD"** chỉ vào biểu đồ đối chứng **nhanh hơn 7.7x SQL**, **F1 = 100%**, **Merchant FPR = 0.0%**, rồi lướt qua tab Swagger `/api/docs` và Prometheus `/metrics` để khép lại phần trình bày chuẩn Production!

---

🎉 **Chúc mừng bạn đã hoàn thành trọn bộ Cẩm Nang GraphShield v4.0!** Bạn hiện đã nắm chắc toàn bộ từ nghiệp vụ ngân hàng, pháp lý Việt Nam, toán học đồ thị, mật mã học, bảo mật production cho đến từng hàm code và câu trả lời phản biện.
