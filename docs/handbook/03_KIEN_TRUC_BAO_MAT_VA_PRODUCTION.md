# Chương 3: Kiến Trúc Bảo Mật, Lưu Trữ Bền Vững & Hạ Tầng Production v4.0

> **Mục tiêu Chương 3:** Một đồ án sinh viên thông thường chỉ cần thuật toán chạy đúng trên laptop. Một hệ thống **đạt chuẩn Production ngân hàng** phải trả lời được 10 câu hỏi sống còn: *Nếu hacker chôm file database thì sao? Nếu nhân viên nội bộ lén sửa log xóa dấu vết thì sao? Nếu 16 luồng gửi tiền cùng lúc, mạng 4G giật bấm gửi 2 lần, hoặc máy chủ mất điện đột ngột thì sao?* Chương này giải thích bình dân toàn bộ **10 lớp giáp Production v4.0** của GraphShield.

---

## 3.1. Lớp Giáp 1: Bảo Vệ Dữ Liệu Cá Nhân Theo Nghị Định 13 — Salted HMAC-SHA256 & AES-256-GCM + AAD

> **Code nguồn:** [`graphshield/privacy.py`](../../graphshield/privacy.py) (`class PrivacyVault`)

Nhiều người mới hay nhầm lẫn giữa **Băm (Hashing)** và **Mã hóa (Encryption)**. GraphShield dùng **cả hai** cho 2 mục đích hoàn toàn khác nhau:

### 1. Ẩn danh 1 chiều trên màn hình giám sát — `Salted HMAC-SHA256` (`privacy.py:75–86`)
- **Bài toán:** Nhân viên trực màn hình SOC (`SOC_ANALYST`) cần thấy sơ đồ dòng tiền và nhận biết 2 giao dịch có cùng đi vào 1 tài khoản rác hay không, **NHƯNG theo Nghị định 13/2023/NĐ-CP họ không được thấy tên thật hay số tài khoản thật của khách hàng**.
- **Cách làm:** Trộn `raw_id` (vd `"MULE_1"`) với chuỗi muối bí mật `GRAPHSHIELD_ND13_SALT` qua hàm băm `HMAC-SHA256`, lấy 12 ký tự hex đầu → tạo thành mã ẩn danh **`hash_a1b2c3d4e5f6`**.
- **2 tính chất vàng:**
  1. **Xác định (Deterministic):** Cùng 1 tài khoản `MULE_1` ở mọi giao dịch đều ra đúng 1 mã `hash_a1b2c3d4e5f6` → Đồ thị vẫn nối cạnh chính xác 100%!
  2. **Một chiều (One-way) & Chống tra bảng cầu vồng (Rainbow Table):** Có `hash_a1b2c3d4e5f6` cũng không thể dịch ngược ra `"MULE_1"`, và nhờ có muối bí mật (`salt`), kẻ xấu không thể lập bảng băm thử sẵn để đoán.
- Đồng thời tên chủ tài khoản được che ký tự bằng `mask_owner_name()` (`"Trần Văn X"` → `"Trần V** *"`).

### 2. Mã hóa tĩnh 2 chiều có xác thực — `AES-256-GCM + PBKDF2 + AAD` (`privacy.py:55–129`)
- **Bài toán:** Khi phát hiện ổ lừa đảo, Trưởng phòng AML (`AML_COMPLIANCE_OFFICER`) hoặc Thanh tra NHNN (`NHNN_AUDITOR`) **cần mở khóa danh tính thật** để lập hồ sơ chuyển Công an / NHNN. Vì vậy danh tính gốc phải được cất trong kho `vault_records`, nhưng **tuyệt đối không được lưu chữ rõ (plaintext) trên ổ cứng**!
- **Quy trình khóa két 4 bước chuẩn PCI-DSS v4.0:**
  1. **Dẫn xuất khóa 256-bit bằng `PBKDF2HMAC` (`100.000` vòng SHA-256):** Biến `GRAPHSHIELD_MASTER_KEY` + `salt` thành khóa AES-256 dài đúng `32 bytes` (`256 bits`), làm chậm mọi nỗ lực dò mật khẩu vét cạn.
  2. **Sinh `nonce` 96-bit ngẫu nhiên (`os.urandom(12)`)** cho **mỗi lần mã hóa**: Dù mã hóa cùng 1 người 2 lần, bản mã sinh ra trên ổ đĩa vẫn khác nhau hoàn toàn.
  3. **Gắn `AAD` (Associated Authenticated Data) = `pseudonym_id`:** Đính chặt mã khóa chính `hash_...` vào thẻ xác thực GCM Tag (16 bytes).
  4. **Lưu vào SQLite WAL (`vault_records`):** Trên ổ cứng chỉ có `(pseudonym_id, nonce_b64, ciphertext_b64)` — **0 byte chữ rõ**!

```text
  JSON PII gốc: {"account_id":"VCB_1029384756", "owner_name":"Nguyễn Thị Bảo Mật", ...}
         │
         ▼  [PBKDF2 100k -> Key 256-bit] + [Random Nonce 96-bit] + [AAD = "hash_xxxx"]
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ AES-256-GCM Encrypt → (nonce_b64, ciphertext_b64 + 128-bit Auth Tag)    │
  └─────────────────────────────────────────────────────────────────────────┘
         │  Lưu vào bảng SQLite vault_records (0 byte chữ rõ trên đĩa!)
         ▼
  Khi giải mã:
   • Sửa dù chỉ 1 bit trong ciphertext trên ổ cứng  ──► Nổ lỗi InvalidTag!
   • Kẻ xấu tráo bản mã của Alice sang dòng của Bob ──► Sai AAD -> Nổ lỗi InvalidTag!
```

> **Kiểm chứng tự động:** Cả hai tình huống tấn công trên (sửa 1 bit bản mã và tráo dòng bản ghi giữa Alice & Bob) đều được kiểm chứng tự động trong [`tests/test_production_hardening.py`](../../tests/test_production_hardening.py) (`test_aes256_gcm_vault_encrypts_pii_at_rest_and_detects_tampering` và `test_vault_aad_prevents_ciphertext_record_swapping`).

---

## 3.2. Lớp Giáp 2: Sổ Cái Kiểm Toán Chuỗi Băm SHA-256 (Chống Nội Gián Sửa Log)

> **Code nguồn:** [`graphshield/storage.py#L136-L284`](../../graphshield/storage.py#L136-L284) (`append_audit_event`, `verify_audit_chain`)

### Vấn đề của nhật ký (Log) truyền thống
Trong hệ thống cũ, nếu một quản trị viên cơ sở dữ liệu (DBA) bị mua chuộc lén mở bảng `audit_log` và sửa số tiền từ `9.500.000` thành `100`, hoặc xóa dấu vết giải mã danh tính khách hàng → **không ai phát hiện ra được**.

### Cơ chế "Mini-Blockchain" trong bảng `audit_chain`
Mỗi sự kiện nhạy cảm (mở khóa Vault, bị chặn RBAC, phát lệnh phong tỏa NAPAS, xuất báo cáo STR, chặn trùng Idempotency...) đều được niêm phong theo công thức dây chuyền:

```text
  GENESIS_HASH = "0000...0000" (64 số 0)

  Bản ghi #1: entry_hash_1 = SHA256( GENESIS_HASH | ts_1 | event_1 | actor_1 | role_1 | target_1 | payload_1 )
                     │
                     ▼  (trở thành prev_hash của bản ghi tiếp theo!)
  Bản ghi #2: entry_hash_2 = SHA256( entry_hash_1 | ts_2 | event_2 | actor_2 | role_2 | target_2 | payload_2 )
                     │
                     ▼
  Bản ghi #3: entry_hash_3 = SHA256( entry_hash_2 | ts_3 | event_3 | actor_3 | role_3 | target_3 | payload_3 )
```

- Khi Thanh tra NHNN hoặc SOC bấm nút **"Xác Thực Chuỗi SHA-256"** (`GET /api/v1/audit/verify`), hàm `verify_audit_chain()` duyệt tuần tự từ `seq_id = 1` đến bản ghi cuối, tính lại mã SHA-256 từng dòng và đối chiếu với `prev_hash` và `entry_hash` lưu trong DB.
- **Chỉ cần nội gián sửa 1 ký tự duy nhất ở bản ghi #3:** mã băm tính lại của dòng #3 sẽ lệch hoàn toàn → API lập tức báo đỏ **`valid: false, broken_at_seq: 3, reason: "ENTRY_HASH_TAMPERED"`**!

---

## 3.3. Lớp Giáp 3: Lưu Trữ Bền Vững SQLite WAL & Khôi Phục Sau Sự Cố

> **Code nguồn:** [`graphshield/storage.py#L22-L99`](../../graphshield/storage.py#L22-L99) (`class DurableStorage`)

### Tại sao dùng chế độ `PRAGMA journal_mode=WAL`?
- Ở chế độ SQLite mặc định (`DELETE` journal), khi có 1 luồng đang ghi, mọi luồng đọc khác đều bị khóa chờ (`database is locked`).
- Ở chế độ **WAL (Write-Ahead Logging)** kết hợp `PRAGMA synchronous=NORMAL` và `self._lock = threading.RLock()`:
  1. Dữ liệu mới được ghi nối tiếp siêu nhanh vào file `.db-wal` riêng mà **không cản luồng đọc**.
  2. Khi máy chủ bị tắt nguồn đột ngột hoặc restart container Docker, toàn bộ dữ liệu trong **5 bảng bền vững** vẫn còn nguyên vẹn 100%:

| Bảng SQLite WAL | Dữ liệu lưu trữ | Mục đích Production |
| :--- | :--- | :--- |
| `vault_records` | `(pseudonym_id, nonce_b64, ciphertext_b64, created_at)` | Kho PII mã hóa AES-256-GCM (0 plaintext) |
| `audit_chain` | `(seq_id, timestamp_utc, event_type, actor_id, actor_role, target_hash, payload_json, prev_hash, entry_hash)` | Sổ cái kiểm toán chống giả mạo SHA-256 |
| `idempotency_records` | `(idem_key, response_json, expires_at)` | Bộ nhớ chống nạp trùng giao dịch sống sót qua restart |
| `freeze_dispatches` | `(dispatch_id, payload_json, signature_hex, created_at)` | Lưu biên bản điện mật phong tỏa NAPAS kèm chữ ký số |
| `transactions_journal` | `(tx_id, source_id, target_id, amount, timestamp, channel)` | Sổ nhật ký giao dịch phục vụ hậu kiểm Luật PCRT |

*(Mẹo hay: Trong unit test tự động, truyền `db_path=":memory:"` để chạy siêu tốc trong RAM không tạo file rác; khi chạy thật `wsgi.py` / Docker, mặc định ghi ra file `data/graphshield_state.db` gắn Docker Volume `graphshield_data`.)*

---

## 3.4. Lớp Giáp 4: Chống Nạp Trùng Giao Dịch Bằng `Idempotency-Key`

> **Code nguồn:** [`graphshield/privacy.py#L192-L247`](../../graphshield/privacy.py#L192-L247) (`class IdempotencyStore`) & [`app.py#L488-L500`](../../app.py#L488-L500)

### Tình huống thực tế hay gặp nhất ở App Mobile Banking
Bạn đang ngồi trong thang máy sóng 4G chập chờn và bấm "Chuyển 9.600.000 đ". Lệnh đi lên tới server GraphShield, server đã nạp giao dịch xong nhưng trên đường trả phản hồi về điện thoại thì rớt mạng. API Gateway tự động **gửi lại (retry)** đúng gói tin đó lần thứ 2!
- **Nếu không có `Idempotency-Key`:** Hệ thống sẽ nạp 2 cạnh giống hệt nhau → tính sai `in_degree`, thổi phồng `inflow` gấp đôi và có thể khóa nhầm khách hàng thật!
- **Cách `IdempotencyStore` xử lý (2 tầng RAM + SQLite WAL, TTL = 600 giây):**
  1. API đọc mã `Idempotency-Key` từ HTTP Header (hoặc thân JSON).
  2. Tra cứu nhanh trong RAM (`self._mem`), nếu không thấy (ví dụ server vừa khởi động lại) thì tra tiếp trong bảng `idempotency_records` của SQLite WAL.
  3. **Nếu tìm thấy:** Không nạp thêm cạnh vào đồ thị! Tăng bộ đếm `idempotency_hits`, ghi sự kiện `IDEMPOTENCY_DUPLICATE_BLOCKED` vào `audit_chain`, và trả về đúng JSON kết quả cũ kèm cờ **`"idempotent_replay": true`**.

---

## 3.5. Lớp Giáp 5: Xác Thực Stateless `HS256 JWT`, `X-API-Key` & Ma Trận Phân Quyền RBAC

> **Code nguồn:** [`graphshield/security.py`](../../graphshield/security.py)

### Tại sao tự hiện thực chuẩn `HS256 JWT` bằng thư viện chuẩn Python (`hmac`, `hashlib`, `base64`)?
- Không phụ thuộc thư viện JWT bên ngoài tránh rủi ro lệch phiên bản (*dependency drift*), dễ kiểm toán từng dòng mã bảo mật.
- Một mã **JWT** gồm 3 đoạn nối bằng dấu chấm: `base64url(Header).base64url(Payload).base64url(HMAC_SHA256_Signature)`:
  - `Header`: `{"alg": "HS256", "typ": "JWT"}` (kiểm tra chặt `alg == "HS256"` để chặn lỗi kinh điển `alg: none`!).
  - `Payload`: `{"sub": subject, "role": role, "iss": "graphshield-aml", "iat": now, "exp": now + ttl}`.
  - `Signature`: So sánh chữ ký bằng **`hmac.compare_digest()`** (so sánh thời gian hằng số — chống tấn công đo thời gian *Timing Attack*!).

### Ma trận 4 Vai trò RBAC (`ROLE_PERMISSIONS` — `security.py:21–34`)

| Vai trò (`role`) | `X-API-Key` mặc định | Đọc đồ thị (`graph:read`) | Nạp GD (`tx:ingest`) | Phong tỏa (`account:freeze`) | **Giải mã PII (`vault:reveal`)** | Kiểm toán (`audit:read/verify`) | Xuất STR (`compliance:str`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CORE_GATEWAY`** | `gs_gw_live_key` | ✅ | ✅ | ❌ | ❌ (`403`) | ❌ | ❌ |
| **`SOC_ANALYST`** | `gs_soc_live_key` | ✅ | ✅ | ✅ | ❌ (**`403`**) | `audit:read` | ❌ (`403`) |
| **`AML_COMPLIANCE_OFFICER`** | `gs_aml_live_key` | ✅ | ✅ | ✅ | ✅ (**`200`**) | ✅ | ✅ (`200`) |
| **`NHNN_AUDITOR`** | `gs_aud_live_key` | ✅ | ❌ (`403`) | ❌ (`403`) | ✅ *(Vault)* | ✅ | ✅ (`200`) |

### Quy tắc vàng chống leo thang đặc quyền (`app.py:652–658`)
- Khi người gọi gửi `Authorization: Bearer <jwt>` hoặc `X-API-Key`, vai trò giải mã từ chữ ký mật mã **LUÔN ĐÈ** bất kỳ trường `officer_role` nào kẻ xấu cố tình giả mạo trong JSON body!
- Trong môi trường triển khai khép kín (`GRAPHSHIELD_STRICT_AUTH=true` và `GRAPHSHIELD_DEMO_AUTH_ENABLED=false`), mọi request không kèm JWT/API-Key hợp lệ lập tức bị chặn **`HTTP 401 Unauthorized`**, và endpoint cấp JWT demo bị khóa **`HTTP 403 DEMO_AUTH_DISABLED`**.

---

## 3.6. Lớp Giáp 6: An Toàn Đa Luồng (`RLock`) & Giới Hạn RAM (`Bounded-Memory Compaction`)

- **Tại sao dùng `threading.RLock()` (Reentrant Lock) thay vì `threading.Lock()`?**
  - Trong `engine.py`, hàm cấp ngoài như `freeze_accounts()` hoặc `_serialize_graph_state()` nắm khóa `self._lock`, sau đó bên trong lại gọi `evaluate_all_risks()` vốn cũng cần `with self._lock:`.
  - Nếu dùng `Lock` thường, chính luồng đó sẽ tự chờ mình mãi mãi (**Self-Deadlock**)! Với **`RLock`**, cùng một luồng có thể vào khóa nhiều tầng lồng nhau an toàn, trong khi các luồng khác phải xếp hàng tuần tự.
  - Bài test `test_multithreaded_concurrency_stress_16_workers` bắn đồng thời **16 luồng × 20 giao dịch = 320 giao dịch** xen kẽ đánh giá rủi ro liên tục → `0 lỗi`, toàn vẹn đúng `320` cạnh!
- **Chống tràn RAM chạy 24/7 (`compact_expired_edges` — `engine.py:181–204`):**
  - Mọi hệ thống giữ đồ thị trong RAM mà chỉ biết `append()` sẽ sớm sập vì **Out-Of-Memory (OOM)** sau vài ngày chạy thật.
  - GraphShield áp đặt 2 trần cứng: `max_retained_window_sec = 3600s` (1 giờ) và `max_edges_in_memory = 50_000` cạnh. Định kỳ mỗi 1.000 giao dịch hoặc khi chạm trần, hệ thống tự cắt bỏ các cạnh cũ, xây lại danh sách kề `out_adj`/`in_adj` sạch sẽ và cộng dồn chỉ số `evicted_edges_total` để báo lên Prometheus!

---

## 3.7. Lớp Giáp 7: Bảo Vệ Hạ Tầng — Rate Limiter (`HTTP 429`) & Core Banking Circuit Breaker

> **Code nguồn:** [`graphshield/resilience.py`](../../graphshield/resilience.py)

### 1. Bộ giới hạn tần suất (`SlidingWindowRateLimiter` — `resilience.py:16–42`)
- Chạy ngay trong hook `@flask_app.before_request` cho mọi đường dẫn `/api/*`.
- Theo dõi từng client (theo `X-API-Key` hoặc IP) bằng hàng đợi `deque` lưu mốc thời gian `time.monotonic()` trong cửa sổ 60 giây.
- Nếu vượt ngưỡng `rate_limit_per_min` (mặc định `600 req/phút`): trả ngay **`HTTP 429 Too Many Requests`** theo chuẩn RFC 7807 kèm header **`Retry-After`** và **`X-RateLimit-Remaining: 0`**, bảo vệ engine khỏi bị ngập lụt DDoS hay lỗi vòng lặp từ phía client.

### 2. Cầu dao tự ngắt bảo vệ Core Banking (`CircuitBreaker` — `resilience.py:45–94`)

```mermaid
stateDiagram-v2
    [*] --> CLOSED: Bình thường (Chạy full Graph + ML)
    CLOSED --> OPEN: Lỗi liên tiếp >= 5 lần (failure_threshold)
    OPEN --> HALF_OPEN: Hết thời gian hồi phục (15s)
    HALF_OPEN --> CLOSED: 1 request thử nghiệm thành công
    HALF_OPEN --> OPEN: Request thử nghiệm vẫn lỗi
```

- **Triết lý ngân hàng khi Cầu dao ngắt (`OPEN` — `degraded_mode: true`):** Không bao giờ được để lỗi ở tầng AML làm tê liệt toàn bộ hệ thống thanh toán quốc gia! Thay vào đó, `fallback_decision(amount_vnd)` áp dụng quy tắc dự phòng siêu tốc:
  - Giao dịch nhỏ **`< 10.000.000 VND`**: **Fail-Open → `ALLOW`** (người dân vẫn mua cà phê, đổ xăng bình thường!).
  - Giao dịch lớn **`>= 10.000.000 VND`**: **Fail-Safe → `CHALLENGE_BIOMETRIC`** (ép quét khuôn mặt CCCD gắn chip theo QĐ 2345!).
- Đồng thời `/readyz` lập tức trả về **`HTTP 503 DEGRADED`** để Kubernetes biết mà chuyển tải sang pod khỏe mạnh khác!

---

## 3.8. Lớp Giáp 8: Điện Mật Phong Tỏa Ký Số `HMAC-SHA256`, Pydantic v2 & Chuẩn Lỗi RFC 7807

1. **Điện mật phong tỏa NAPAS ký số (`engine.py:901–967`):**
   - Khi khóa mạng lưới Mule, hệ thống tạo biên bản `NAPAS-FRZ-<8HEX>` liệt kê 3 tín hiệu song song: `CORE_BANKING_DEBIT_FREEZE`, `ATM_POS_CASHOUT_BLOCK`, `NAPAS_247_INTERBANK_HASH_BROADCAST`.
   - Chuẩn hóa JSON theo khóa sắp xếp (`sort_keys=True`) rồi ký bằng khóa bí mật `NAPAS_WEBHOOK_SECRET` qua **HMAC-SHA256** → gắn trường `signature_sha256`. Phía NAPAS / Core Banking dùng `verify_webhook_signature()` xác nhận đúng lệnh do GraphShield phát ra, chống giả mạo lệnh phong tỏa!
2. **Kiểm định đầu vào chặt bằng Pydantic v2 (`graphshield/schemas.py`):**
   - Chặn mã tài khoản chứa ký tự độc hại kiểu SQL Injection (`"ACC; DROP TABLE--"`) bằng regex `^[A-Za-z0-9_\-\.]{2,64}$`.
   - Chặn số tiền âm (`amount > 0` và `<= 500 tỷ VND`), chặn tự chuyển cho chính mình (`source_id != target_id`).
   - Mọi lỗi đều trả đúng chuẩn quốc tế **RFC 7807 Problem Details** (`type`, `title`, `status`, `detail`, `error_code`, `request_id`, `errors`) với mã **`HTTP 422`**.
3. **Hardened Security Headers (`app.py:326–334`):**
   - Mọi phản hồi HTTP tự động gắn: `X-Request-ID` (mã truy vết xuyên suốt log), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` (chống Clickjacking), `Referrer-Policy: strict-origin-when-cross-origin`, và `Cache-Control: no-store` trên mọi API tài chính!

---

## 3.9. Lớp Giáp 9 & 10: Vận Hành Production — Observability, Container Docker & CI/CD

| Thành phần Ops | File / Endpoint | Vai trò trong thực tế Production |
| :--- | :--- | :--- |
| **WSGI Server** | [`wsgi.py`](../../wsgi.py) | Chạy bằng **Waitress (8 threads)** trên Windows hoặc **Gunicorn (4 workers × 4 threads)** trên Linux/Docker; bắt tín hiệu `SIGINT`/`SIGTERM` đóng DB an toàn (*Graceful Shutdown*). |
| **Kubernetes Probes** | `GET /healthz` & `GET /readyz` | `/healthz` kiểm tra tiến trình còn sống (`200`). `/readyz` chạy tự kiểm tra sâu 3 thành phần: **SQLite WAL (`SELECT 1`)**, **AES-256-GCM encrypt/decrypt roundtrip**, và **Circuit Breaker != OPEN** (`200 READY` hoặc `503 DEGRADED`). |
| **Prometheus Metrics** | `GET /metrics` & [`deploy/prometheus.yml`](../../deploy/prometheus.yml) | Xuất 15+ chỉ số chuẩn OpenMetrics (số đỉnh/cạnh, cạnh đã dọn GC, số ổ Smurfing/Tarjan, tổng tiền bảo toàn VND, độ trễ avg/max, lượt Rate Limit 429, lượt giải mã Vault, trạng thái Circuit Breaker...). Prometheus cào mỗi `15 giây`. |
| **Structured JSON Log** | [`graphshield/logging_utils.py`](../../graphshield/logging_utils.py) | Ghi log 1 dòng JSON UTF-8 chuẩn máy đọc cho ELK Stack / Splunk / Datadog kèm `timestamp`, `request_id`, `method`, `path`, `status`, `latency_ms`. |
| **OpenAPI 3.1 Swagger** | `GET /api/docs` & `/api/openapi.json` | Tài liệu API tương tác trực tiếp ngay trên trình duyệt để đội tích hợp Core Banking thử gọi từng endpoint. |
| **Docker Hardened** | [`Dockerfile`](../../Dockerfile) & [`docker-compose.yml`](../../docker-compose.yml) | Chạy bằng user **`graphshield` (non-root)** chống leo thang quyền container; gắn `HEALTHCHECK` tự động; chỉ cần `docker compose up --build -d` là bật trọn bộ API + Prometheus! |
| **GitHub Actions CI** | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | Mỗi lần push lên `main`, tự động chạy trên **Python 3.11 & 3.12**: (1) So khớp `diff -u index.html templates/index.html`, (2) Chạy đủ **36 bài test Pytest**, (3) Tái lập benchmark 5.000 GD và ép điều kiện `F1 >= 99.0%`, `Merchant FPR == 0.0%`. |

---

> 👉 **Tiếp theo: [Chương 4: Giải Phẫu Chi Tiết Từng File Code, Class & Hàm Trong Dự Án](04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md)**
