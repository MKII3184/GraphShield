# Chương 4: Giải Phẫu Chi Tiết Từng File Code, Class & Hàm Trong Dự Án

> **Mục tiêu Chương 4:** Khi mở thư mục `GraphShield` trong VS Code, bạn sẽ không còn cảm thấy choáng ngợp. Chương này đóng vai trò **bản đồ X-quang giải phẫu từng file, từng class và từng hàm quan trọng**, giải thích chúng kết nối với nhau như thế nào và từng đoạn code then chốt làm nhiệm vụ gì.

---

## 4.1. Bản Đồ Phụ Thuộc Giữa Các Module (Architecture Map)

```mermaid
flowchart TD
    WSGI["wsgi.py<br/>(Waitress / Gunicorn Runner)"] --> APP["app.py<br/>(Flask Factory create_app + REST API v1)"]
    UI["templates/index.html & index.html<br/>(SOC UI Zero-Jitter + LocalEngine)"] -->|HTTP Fetch / JSON| APP

    APP --> CFG["graphshield/config.py<br/>(GraphShieldConfig.from_env)"]
    APP --> SCH["graphshield/schemas.py<br/>(Pydantic v2 + RFC 7807)"]
    APP --> SEC["graphshield/security.py<br/>(HS256 JWT + X-API-Key + RBAC)"]
    APP --> RES["graphshield/resilience.py<br/>(RateLimiter + CircuitBreaker + Metrics)"]
    APP --> LOG["graphshield/logging_utils.py<br/>(JsonLogFormatter)"]
    APP --> OAI["graphshield/openapi.py<br/>(OpenAPI 3.1 + Swagger UI)"]
    APP --> SCN["graphshield/scenarios.py<br/>(4 Kịch bản Demo)"]
    APP --> PRV["graphshield/privacy.py<br/>(AES-256-GCM Vault + IdempotencyStore)"]
    APP --> ENG["graphshield/engine.py<br/>(TemporalTransactionGraph + ML)"]
    APP --> STG["graphshield/storage.py<br/>(SQLite WAL + SHA-256 Audit Chain)"]

    SCN --> ENG
    ENG --> MDL["graphshield/models.py<br/>(4 Dataclasses)"]
    ENG --> STG
    PRV --> STG
    SEC --> CFG
    BM["benchmarks/benchmark_graph_vs_sql.py"] --> DAT["graphshield/dataset.py<br/>(5,000 TX Generator)"]
    BM --> ENG
```

**Nhận xét kiến trúc (Clean Modular Design):**
- Không có vòng phụ thuộc chéo (*Zero Circular Imports*): `models.py`, `config.py`, `storage.py`, `schemas.py`, `resilience.py`, `logging_utils.py` là các khối nền độc lập.
- `app.py` đóng vai trò **nhạc trưởng (Composition Root)** khởi tạo tất cả dịch vụ bên trong `create_app(config)` và gắn vào `flask_app.extensions["graphshield"]` — giúp viết unit test độc lập cho từng cấu hình cực kỳ sạch sẽ!

---

## 4.2. Giải Phẫu 12 Module Trong Gói `graphshield/`

### 1. `graphshield/config.py` (96 dòng) — Cấu hình 12-Factor
- **`_parse_bool(val, default)` & `_parse_api_keys(raw)`**: Bộ phân tích an toàn biến môi trường kiểu chuỗi `"true"/"false"` và chuỗi API key dạng `"key1:ROLE1,key2:ROLE2"`.
- **`@dataclass class GraphShieldConfig`**: Chứa toàn bộ 18 tham số vận hành (`db_path`, `master_key`, `nd13_salt`, `jwt_secret`, `napas_webhook_secret`, `strict_auth`, `demo_auth_enabled`, `rate_limit_per_min`, `sliding_window_sec=300.0`, `max_retained_window_sec=3600.0`, `max_edges_in_memory=50_000`, `circuit_failure_threshold=5`, `circuit_recovery_timeout_sec=15.0`...).
- **`GraphShieldConfig.from_env()`**: Đọc từ `os.environ` với giá trị mặc định an toàn cho môi trường dev/demo; khi lên production chỉ cần nạp biến trong `.env` hoặc Kubernetes Secrets mà không cần sửa code.

### 2. `graphshield/models.py` (83 dòng) — 4 Mô Hình Dữ Liệu Lõi
Mỗi dataclass đều có `.to_dict()` (dùng `dataclasses.asdict`) để xuất JSON gọn gàng:
- **`AccountNode`** (Đỉnh đồ thị): `account_id`, `owner_name`, `bank_code`, `kyc_status` (`VERIFIED_CHIP`, `ENTERPRISE`, `BASIC`, `UNVERIFIED`, `FAKE_ID`), `account_age_days`, `balance`, `role`, `is_whitelisted_merchant`, `tax_id`, `status` (`ACTIVE`/`FROZEN`), và tọa độ tĩnh `x, y` phục vụ giao diện Zero-Jitter.
- **`TransactionEdge`** (Cạnh có hướng): `tx_id`, `source_id`, `target_id`, `amount`, `timestamp`, `channel`, `idempotency_key`.
- **`RiskBreakdown`** (Bảng điểm giải thích được): `total_score`, 4 điểm thành phần (`pattern_score`, `kyc_score`, `velocity_score`, `centrality_score`), `ml_anomaly_prob`, `decision`, danh sách chuỗi giải thích `reasons`, `drain_rate`, `min_holding_seconds`, `in_degree`, `out_degree`, `inflow_vnd`, `outflow_vnd`.
- **`AlertEvent`** (Cảnh báo sự cố): `alert_id`, `severity` (`INFO`/`WARN`/`DANGER`/`CRITICAL`), `pattern_type`, `title`, `detail`, `involved_nodes`, `timestamp_str`, `risk_score`.

### 3. `graphshield/schemas.py` (100 dòng) — Hợp Đồng Kiểm Định Pydantic v2 & RFC 7807
- **`ACCOUNT_ID_REGEX = r"^[A-Za-z0-9_\-\.]{2,64}$"`**: Chặn ký tự lạ/injection.
- **`TransactionIngestSchema`**: Kiểm tra `amount > 0` và `<= 500 tỷ`, `channel` thuộc 4 giá trị hợp lệ, và `@field_validator("target_id")` `check_not_self_transfer` cấm tự chuyển cho chính mình.
- **`FreezeRequestSchema`**, **`VaultRevealSchema`**, **`DemoSessionSchema`**: Kiểm định chặt đầu vào cho các API phong tỏa, giải mã Vault và cấp JWT phiên SOC.
- **`problem_payload(...)`**: Tạo JSON lỗi chuẩn quốc tế **RFC 7807 Problem Details** (`type`, `title`, `status`, `detail`, `error_code`, `request_id`, `success: False`, `errors`).

### 4. `graphshield/storage.py` (372 dòng) — SQLite WAL & Sổ Cái Chuỗi Băm SHA-256
- **`class DurableStorage`**: Dùng `sqlite3.connect(db_path, check_same_thread=False)` được bảo vệ hoàn toàn bằng `self._lock = threading.RLock()`.
- **`_init_schema()`**: Bật `PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA foreign_keys=ON;` và khởi tạo 5 bảng (`vault_records`, `audit_chain`, `idempotency_records`, `freeze_dispatches`, `transactions_journal`).
- **Nhóm Vault:** `upsert_vault_record()`, `get_vault_record()`, `count_vault_records()`.
- **Nhóm Audit Chain:**
  - `_compute_entry_hash(...)`: Ghép 7 trường bằng dấu `|` bắt đầu từ `prev_hash` rồi tính `hashlib.sha256(...).hexdigest()`.
  - `append_audit_event(...)`: Lấy `entry_hash` của dòng cuối (hoặc `GENESIS_HASH = "0"*64` nếu bảng rỗng), tính băm mới và `INSERT` nguyên tử trong khóa `_lock`.
  - `verify_audit_chain()`: Đọc toàn bộ `audit_chain ORDER BY seq_id ASC`, kiểm tra từng mắt xích. Nếu sai `prev_hash` trả `PREV_HASH_MISMATCH`; nếu sai `entry_hash` trả `ENTRY_HASH_TAMPERED` kèm đúng số thứ tự `broken_at_seq`.
- **Nhóm Idempotency, Freeze & Journal:** `get_idempotency_record()` (tự xóa bản ghi hết hạn TTL), `set_idempotency_record()`, `save_freeze_dispatch()`, `list_freeze_dispatches()`, `append_transaction_journal()`, `health_check()`.

### 5. `graphshield/privacy.py` (247 dòng) — Kho Riêng Tư AES-256-GCM & Idempotency Bền Vững
- **`class PrivacyVault`**:
  - `ALLOWED_REVEAL_ROLES = {"AML_COMPLIANCE_OFFICER", "CHIEF_RISK_OFFICER", "NHNN_AUDITOR"}`.
  - `_derive_aes256_key()`: Dẫn xuất khóa 32-byte từ `master_key` + `salt` bằng `PBKDF2HMAC(SHA256, iterations=100_000)`.
  - `self_check_crypto()`: Chạy mã hóa/giải mã mẫu `"ok"` phục vụ `/readyz`.
  - `hash_identifier(raw_id)`: Băm `HMAC-SHA256` có cache nội bộ trả về `hash_<12hex>`.
  - `_encrypt_record()` / `_decrypt_record()`: Sinh `os.urandom(12)` nonce, mã hóa bằng `AESGCM` với **`aad = pseudonym_id.encode("utf-8")`**.
  - `register_account()` & `pseudonymize_node(node_dict, masked)`: Lưu bản mã vào DB và trả bản sao đã che/không che tên cho UI.
  - `authorize_reveal(identifier, officer_role, reason, actor_id)`: Kiểm tra role; nếu trái phép ghi `VAULT_REVEAL_DENIED` và trả `None`; nếu hợp lệ thì giải mã AES-256-GCM, ghi `VAULT_REVEAL_AUTHORIZED` vào `audit_chain` và trả hồ sơ gốc.
- **`class IdempotencyStore`**: Bộ nhớ đệm 2 tầng (`self._mem` trong RAM + `self._storage` trong SQLite WAL), có `hit_count`, `_prune_mem()`, `get()`, `set()`, `clear()`.

### 6. `graphshield/security.py` (143 dòng) — HS256 JWT, `X-API-Key` & RBAC
- **`ROLE_PERMISSIONS`**: Từ điển ánh xạ 4 vai trò sang tập chuỗi quyền dạng `resource:action` (`tx:ingest`, `vault:reveal`, `compliance:str`...).
- **`@dataclass(frozen=True) class Principal`**: Đại diện cho người gọi đã xác thực (`subject`, `role`, `auth_method`, hàm `has_permission(perm)`).
- **`issue_jwt()` & `verify_jwt()`**: Tạo và kiểm tra JWT `HS256`, từ chối mọi token sai cấu trúc (`MALFORMED_JWT`), sai thuật toán (`UNSUPPORTED_JWT_ALG`), sai chữ ký (`INVALID_JWT_SIGNATURE` dùng `hmac.compare_digest`), hết hạn (`EXPIRED_JWT`) hoặc sai vai trò (`INVALID_JWT_ROLE`).
- **`sign_webhook_payload()` & `verify_webhook_signature()`**: Ký và kiểm tra chữ ký điện mật webhook NAPAS.
- **`resolve_principal(...)`**: Ưu tiên kiểm tra `Authorization: Bearer ...`, tiếp đến `X-API-Key`; nếu không có cả hai thì trả `AUTH_REQUIRED` khi `strict_auth=True` hoặc trả `Principal("demo_session", fallback_role, "demo_fallback")` khi `strict_auth=False`.

### 7. `graphshield/resilience.py` (208 dòng) — Rate Limiter, Circuit Breaker & Prometheus
- **`SlidingWindowRateLimiter`**: Dùng `defaultdict(deque)` + `threading.Lock`, phương thức `allow(client_key)` trả bộ 3 `(allowed, remaining, reset_sec)`.
- **`CircuitBreaker`**: 3 trạng thái `CLOSED / OPEN / HALF_OPEN`, phương thức `allow_request()`, `record_success()`, `record_failure()`, `fallback_decision(amount_vnd)` và `state_numeric()` (`0 / 1 / 2` cho Prometheus).
- **`MetricsRegistry`**: Lưu an toàn đa luồng các bộ đếm HTTP, giao dịch, độ trễ `deque(maxlen=500)` và hàm `render_prometheus_text(...)` xuất chuẩn OpenMetrics `text/plain; version=0.0.4`.

### 8. `graphshield/engine.py` (1.013 dòng) — Trái Tim Phân Tích Đồ Thị & Học Máy
Đây là file quan trọng nhất trong dự án, chia làm **6 khối rõ ràng**:

| Khối chức năng | Dòng code | Phương thức chính & Vai trò |
| :--- | :---: | :--- |
| **1. Singleton ML** | `L41–86` | `_get_shared_ml_model()`: Khởi tạo 1 lần duy nhất mô hình `IsolationForest(n_estimators=80, contamination=0.04, random_state=2345)` trên 460 mẫu chuẩn VN. |
| **2. Quản lý Đồ thị & RAM** | `L89–267` | `add_node()`, `get_or_create_node()` (xếp tọa độ xoắn ốc tỷ lệ vàng `2.39996 rad` khi tạo nút mới không gây nhảy hình), `add_transaction()`, `compact_expired_edges()` (dọn RAM), `_get_active_edges()` (cửa sổ `300s`), `_is_protected_merchant()`. |
| **3. Cơ chế 1: Smurfing** | `L272–368` | `detect_smurfing_fanout_fanin()`: Tìm `FULL_FANOUT_FANIN` (2-hop, `>= 3` mule, `7M–10M`, bảo toàn `80%–105%`) và `PRE_AGGREGATION_SMURFING` (cảnh báo sớm). |
| **4. Cơ chế 2: Tarjan Lặp** | `L373–525` | `detect_tarjan_cycles()`: Tarjan's SCC bằng **ngăn xếp tường minh `call_stack`** (`O(\|V\|+\|E\|)`), nhánh `len(scc) > 32` cho chu trình khổng lồ, nhánh trích chu trình sơ cấp `3..8` đỉnh cho SCC nhỏ, lọc `value_retention >= 0.80`. |
| **5. Cơ chế 3 & 4: Velocity + Risk** | `L530–896` | `compute_drain_velocity()` (dùng `bisect.bisect_left`), `evaluate_all_risks()` (tổng hợp 4 trọng số + `IsolationForest` + gán quyết định `ALLOW / CHALLENGE_BIOMETRIC / PROTECTIVE_HOLD / BLOCK_AND_FREEZE`), `_build_alerts()`. |
| **6. Phong tỏa ký số NAPAS** | `L901–1013` | `_sign_dispatch()` & `freeze_accounts()`: Hỗ trợ 2 chế độ `auto_ring` (khóa hết `BLOCK_AND_FREEZE`, trừ Merchant Whitelist và giữ `ACTIVE` cho Victim) và `single`, ký HMAC-SHA256, lưu DB & ghi Audit Chain. |

### 9–12. Các Module Hỗ Trợ Còn Lại Trong `graphshield/`
- **`graphshield/logging_utils.py`** (44 dòng): `JsonLogFormatter`, `configure_json_logger()`, `log_event()` ghi log JSON 1 dòng ra `stdout`.
- **`graphshield/openapi.py`** (132 dòng): `build_openapi_spec()` tạo từ điển đặc tả OpenAPI 3.1.0 đầy đủ và `SWAGGER_UI_HTML` nhúng Swagger UI v5.
- **`graphshield/scenarios.py`** (166 dòng): `SCENARIO_METADATA` + `load_scenario_into_engine(engine, scenario_key)` nạp 4 kịch bản xác định (`normal`, `smurfing`, `circular`, `merchant_whitelist`) và tự động chạy `evaluate_all_risks()`.
- **`graphshield/dataset.py`** (289 dòng): `generate_vietqr_napas_dataset(output_csv_path, total_target_tx=5000, seed=2345)` sinh 600 tài khoản thường + 10 chuỗi Merchant + 15 ổ Smurfing (75 TK tội phạm, 120 cạnh) + 10 ổ Circular (40 TK tội phạm, 40 cạnh) + 200 giao dịch Merchant + 4.640 giao dịch P2P bình thường → xuất ra `data/simulated_vietqr_napas_5000.csv`.

---

## 4.3. Giải Phẫu `app.py` (818 dòng) & `wsgi.py` (70 dòng)

### `app.py` — Lớp Điều Phối Web & REST API
- **`create_app(config=None)`** (`L97–803`): Mô hình **Flask Application Factory** — mỗi lần gọi tạo ra 1 hệ sinh thái biệt lập (`DurableStorage`, `TemporalTransactionGraph`, `PrivacyVault`, `IdempotencyStore`, `SlidingWindowRateLimiter`, `CircuitBreaker`, `MetricsRegistry`) gắn vào `flask_app.extensions["graphshield"]`.
- **2 Request Lifecycle Hooks** (`L295–347`):
  - `@flask_app.before_request`: Gán `g.request_id` (lấy từ `X-Request-ID` hoặc sinh mới 12 ký tự), bấm giờ `g.start_ts`, và kiểm tra `rate_limiter.allow()` cho mọi `/api/*` (trả `429` nếu vượt ngưỡng).
  - `@flask_app.after_request`: Gắn các HTTP Security Headers (`X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, `X-RateLimit-*`), cập nhật `metrics_reg.observe_http()`, và ghi log JSON.
- **Helper `_authenticate()` (`L143–185`)**: Gọi `resolve_principal()`, trả `401` nếu xác thực thất bại, kiểm tra `principal.has_permission(required_permission)`, nếu thiếu quyền thì ghi `RBAC_PERMISSION_DENIED` vào Audit Chain và trả `403`.
- **Helper `_serialize_graph_state(masked)` (`L187–290`)**: Nắm `graph_engine._lock`, chạy ẩn danh hóa `vault.pseudonymize_node()` trên từng đỉnh, tô màu nhóm trực quan (`_determine_visual_group`), tô màu cạnh (`#ef4444` đỏ cho luồng về Trùm, `#f59e0b` cam cho nhánh Smurfing/Cycle, `#10b981` xanh cho sạch), và đóng gói toàn bộ `nodes`, `edges`, `alerts`, `audit_trail`, `metrics`.
- **Danh sách đầy đủ Endpoint (hỗ trợ song song `/api/v1/*` và alias `/api/*`):**
  - Operations: `/`, `/healthz`, `/readyz`, `/metrics`, `/api/health`, `/api/docs`, `/api/openapi.json`.
  - Auth & Graph: `POST /api/v1/auth/session`, `GET/POST /api/v1/scenario/<name>`, `GET /api/v1/graph`.
  - Core AML & Active Defense: `POST /api/v1/transactions`, `POST /api/v1/freeze`, `POST /api/v1/privacy/reveal`.
  - Compliance & Benchmark: `GET /api/v1/audit/verify`, `GET /api/v1/compliance/str-report`, `GET /api/v1/benchmark`, `POST /api/analyze` (tương thích ngược).
- **Khối xuất tương thích ở cuối file (`L807–812`):** Tạo sẵn `app = create_app()` cùng các alias `engine`, `privacy_vault`, `idempotency_store`, `storage` để `gunicorn wsgi:app` và các test cũ import trực tiếp.

### `wsgi.py` — Bộ Chạy Production Đa Luồng
- Hàm `run_server(flask_app)` in banner chứa 4 URL quan trọng (Dashboard, Swagger Docs, Prometheus Metrics, Readiness Probe), ưu tiên dùng **`waitress.serve(..., threads=8)`** nếu có cài đặt, ngược lại dùng `werkzeug.serving.make_server(..., threaded=True)` kèm bộ lắng nghe tín hiệu **`signal.SIGINT` / `SIGTERM`** để đóng `storage.close()` sạch sẽ trước khi thoát.

---

## 4.4. Giải Phẫu Giao Diện SOC Dashboard (`templates/index.html` & `index.html`)

> **Quy tắc bất biến:** File `index.html` ở thư mục gốc (cho GitHub Pages) và `templates/index.html` (cho Flask) **phải luôn giống hệt nhau 100%** (được CI kiểm tra bằng `diff -u index.html templates/index.html`).

### 3 Điểm Kỹ Thuật Xuất Sắc Trong Giao Diện (`1.338` dòng)

1. **Kiến trúc Dual-Runtime Tự Động (`detectBackend()` — `L827–851`):**
   - Khi mở trang, JS tự gọi `fetch('/api/health')` với timeout `1.4 giây` (bỏ qua nếu đang chạy trên tên miền `github.io`).
   - Nếu Flask Python Backend phản hồi `200 OK` → Bật **`API_MODE = true`** (hiện huy hiệu xanh `LIVE PYTHON PROD`, hiện nút `OpenAPI`, tự xin HS256 JWT qua `switchRbacRole()`).
   - Nếu mở trực tiếp trên GitHub Pages hoặc mở file offline → Bật **`API_MODE = false`** (hiện huy hiệu `STANDALONE ENGINE`), mọi nút bấm chuyển sang chạy bộ máy **`LocalEngine`** (`L455–822`) viết bằng JavaScript thuần chứa đầy đủ 4 kịch bản, Smurfing, Tarjan, Drain Velocity, RBAC 403/200, Idempotency và Audit Chain!

2. **Bố Cục Tĩnh Zero-Jitter (`initNetworkCanvas()` — `L874–893`):**
   - Trong cấu hình `vis.Network`:
     ```javascript
     physics: { enabled: false }, // STRICT ZERO-JITTER STATIC LAYOUT
     ```
   - Mọi đỉnh đều có tọa độ `(x, y)` xác định từ trước (ví dụ Kịch bản 2 đặt `VICTIM_HOA` bên trái `x=-380`, 4 `MULE` xếp thẳng hàng giữa `x=-20`, `MASTER_ATM` bên phải `x=+350`), không bật hiệu ứng nhấp nháy `animate-ping`/`animate-pulse`, và khi gọi `network.fit({ animation: false })` đồ thị đứng im sắc nét tức thì — không bao giờ giật lắc gây khó chịu!

3. **Tương Tác Trực Tiếp Không Dùng Popup `alert()` Xấu Xí:**
   - Sử dụng 3 Modal sạch sẽ (`#tx-modal` tiêm giao dịch sống kèm 3 preset nhanh và nút `regenerateIdemKey()`, `#benchmark-modal` vẽ thanh so sánh độ trễ SQL vs GraphShield, `#freeze-modal` hiển thị biên bản điện mật NAPAS có chữ ký HMAC-SHA256) và hộp thông báo nổi `#toast-box` tự ẩn sau `4.8 giây`.

---

## 4.5. Giải Phẫu Benchmark & Bộ 36 Bài Kiểm Thử Tự Động (`tests/`)

### `benchmarks/benchmark_graph_vs_sql.py` (350 dòng)
- `_run_sql_multihop_benchmarks(rows)`: Tạo bảng SQLite trong RAM với 5.000 dòng, đánh 2 chỉ mục B-Tree `(source_id, timestamp)` & `(target_id, timestamp)`, rồi đo thực tế truy vấn `SELF-JOIN` 2-hop, 3-hop, 4-hop, 5-hop.
- `_run_graphshield_benchmarks(rows, accounts)`: Đo (1) `ingestion_tps` nạp 5.000 cạnh, (2) trượt cửa sổ `400s` mỗi bước `200s` suốt trục thời gian để tính `avg_window_eval_ms`, `p95_window_eval_ms` và ma trận nhầm lẫn (`TP, FP, FN, TN, Precision, Recall, F1, Merchant FPR`), (3) đo đối chứng trực tiếp trên cùng 5.000 cạnh để so tốc độ với SQLite.

### Danh Mục Đầy Đủ 36 Bài Kiểm Thử Tự Động (`python -X utf8 -m pytest -v`)

#### File 1: `tests/test_graphshield.py` (18 Tests — Lõi Thuật Toán & Tích Hợp REST API)
| # | Tên hàm test | Kiểm chứng điều gì? |
| :-: | :--- | :--- |
| 1 | `test_normal_scenario_all_allowed` | Kịch bản 1: 100% `ALLOW`, điểm `< 25`, độ trễ `< 100ms` |
| 2 | `test_smurfing_fanout_fanin_detection` | Kịch bản 2: Bắt đúng 4 mule + 1 boss (`>= 85`, `BLOCK_AND_FREEZE`), `VICTIM_HOA` nhận `PROTECTIVE_HOLD` |
| 3 | `test_pre_aggregation_smurfing_burst_detected` | Bắt sớm `PRE_AGGREGATION_SMURFING` khi mới có 3 lệnh tỏa ra tài khoản rác chưa kịp gom |
| 4 | `test_tarjan_cycle_detection_and_latency` | Kịch bản 3: Bắt vòng 4 ngân hàng, `value_retention >= 95%`, cả 4 đỉnh `>= 85` |
| 5 | `test_tarjan_ignores_acyclic_dag` | Đồ thị không vòng (`A → B → C → D`) trả về đúng `0` chu trình |
| 6 | `test_merchant_whitelist_zero_false_positives` | Kịch bản 4: Highlands Coffee nhận 8 GD (có 9.5M) nhưng `Dr=0%` → điểm `< 20`, `ALLOW` |
| 7 | `test_drain_velocity_and_holding_time_calculation` | Xác nhận tính chính xác `min_holding_seconds = 45.0s` và `drain_rate = 9.4/9.5` |
| 8 | `test_auto_freeze_ring_protects_victim_and_freezes_mules` | Khóa đúng 5 tài khoản tội phạm, giữ nguyên `VICTIM_HOA = ACTIVE`, bảo toàn `>= 37tr` |
| 9 | `test_privacy_vault_pseudonymization_and_authorized_reveal` | Ẩn danh `hash_*`, chặn `INTERN_VIEWER`, cho phép `AML_COMPLIANCE_OFFICER` + ghi audit |
| 10 | `test_idempotency_store_caches_and_counts_hits` | Cache `IdempotencyStore` trả lại kết quả cũ và tăng `hit_count` |
| 11 | `test_api_index_and_health` | `GET /` trả trang Web và `GET /api/health` trả `ONLINE` + khung pháp lý |
| 12 | `test_api_all_four_scenarios_and_privacy_masking` | Cả 4 kịch bản với `?masked=true` đều che `hash_*`; kịch bản sai trả `404` |
| 13 | `test_api_live_transaction_and_idempotency_deduplication` | Bắn 2 lần `POST /api/transactions` trùng `Idempotency-Key` chỉ nạp đúng 1 cạnh |
| 14 | `test_api_freeze_and_reveal_endpoints` | Kiểm thử tích hợp `POST /api/freeze` + `POST /api/privacy/reveal` |
| 15 | `test_api_benchmark_endpoint` | `GET /api/benchmark` trả đủ 5.000 GD và `merchant_fpr_pct == 0.0` |
| 16 | `test_api_legacy_analyze_endpoint` | Kiểm tra tương thích ngược `POST /api/analyze` |
| 17 | `test_sliding_window_prunes_stale_edges` | Cửa sổ trượt `300s` loại bỏ hoàn toàn giao dịch cũ hơn 1.200 giây |
| 18 | `test_dataset_generator_reproducible` | Sinh dữ liệu với `seed=2345` tái lập chính xác đủ 10 merchant và cả 2 loại gian lận |

#### File 2: `tests/test_production_hardening.py` (18 Tests — Tăng Cứng Production v4.0)
| # | Tên hàm test | Kiểm chứng điều gì? |
| :-: | :--- | :--- |
| 19 | `test_aes256_gcm_vault_encrypts_pii_at_rest_and_detects_tampering` | Mở thẳng file SQLite xác nhận **0 byte plaintext**; lật 1 bit bản mã → nổ `InvalidTag` |
| 20 | `test_sha256_audit_chain_detects_insider_database_tampering` | Sửa lén bản ghi #3 trực tiếp trong SQLite → `verify_audit_chain()` tóm đúng `broken_at_seq=3` |
| 21 | `test_durable_wal_crash_recovery_preserves_vault_idempotency_and_audit` | Đóng tiến trình 1, mở tiến trình 2 trên cùng file `.db` → Vault, Idempotency & Audit Chain còn nguyên |
| 22 | `test_iterative_tarjan_handles_2500_deep_cycle_without_recursion_error` | Chu trình **2.500 đỉnh** (vượt 2.5x giới hạn đệ quy Python) chạy mượt không `RecursionError` |
| 23 | `test_bounded_memory_compaction_evicts_stale_edges` | `compact_expired_edges()` dọn sạch 40 cạnh hết hạn, giữ đúng 10 cạnh mới |
| 24 | `test_multithreaded_concurrency_stress_16_workers` | Stress test **16 luồng song song** nạp 320 cạnh xen kẽ chấm rủi ro → 0 race condition |
| 25 | `test_jwt_issue_verify_tamper_and_expiry` | Kiểm tra phát hành JWT, phát hiện sửa chữ ký và phát hiện token hết hạn `exp` |
| 26 | `test_strict_rbac_401_403_200_and_api_key_auth` | Kiểm tra đủ ma trận `401` (chưa auth), `403` (`SOC_ANALYST`), `200` (`AML_COMPLIANCE_OFFICER`) & `X-API-Key` |
| 27 | `test_pydantic_v2_strict_validation_returns_rfc7807_422` | Chặn số tiền âm, tự chuyển cho mình, và chuỗi SQL Injection bằng `HTTP 422` RFC 7807 |
| 28 | `test_rate_limiter_enforces_http_429` | Request thứ 6 vượt hạn mức `5 req/min` nhận `HTTP 429` + header `Retry-After` |
| 29 | `test_circuit_breaker_lifecycle_and_degraded_fallback` | Kiểm tra đủ vòng đời `CLOSED → OPEN → HALF_OPEN → CLOSED` và fallback `<10M ALLOW` / `>=10M BIOMETRIC` |
| 30 | `test_signed_napas_freeze_warrant_hmac_verification` | Xác thực chữ ký `signature_sha256` trên biên bản phong tỏa NAPAS bằng đúng/sai khóa bí mật |
| 31 | `test_observability_probes_prometheus_openapi_and_security_headers` | Kiểm tra `/healthz`, `/readyz`, `/metrics`, `/api/openapi.json`, `/api/docs`, `/api/v1/audit/verify` & Security Headers |
| 32 | `test_demo_auth_disabled_in_locked_production` | Khi `demo_auth_enabled=False`, `POST /api/v1/auth/session` bị khóa `HTTP 403 DEMO_AUTH_DISABLED` |
| 33 | `test_circuit_breaker_open_triggers_degraded_mode_on_ingest` | Khi Circuit Breaker `OPEN`, giao dịch đi qua `degraded_mode=True` và `/readyz` trả `503` |
| 34 | `test_nhnn_auditor_role_permissions_matrix` | Thanh tra `NHNN_AUDITOR` được verify Audit & xuất STR (`200`), bị cấm phong tỏa/nạp GD (`403`) |
| 35 | `test_vault_aad_prevents_ciphertext_record_swapping` | Tráo ciphertext của Alice sang dòng Bob trong DB → sai AAD → nổ `InvalidTag` |
| 36 | `test_invalid_bearer_jwt_rejected_with_401` | Từ chối JWT rác và scheme `Basic` không hợp lệ với `HTTP 401` |

---

> 👉 **Tiếp theo: [Chương 5: Truy Vết Luồng Chạy End-to-End & Cẩm Nang Bảo Vệ Đồ Án](05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md)**
