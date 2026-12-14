# 🛡️ GraphShield v4.0 Production — Real-time Core Banking AML & Anti-Mule Middleware

[![CI](https://github.com/MKII3184/GraphShield/actions/workflows/ci.yml/badge.svg)](https://github.com/MKII3184/GraphShield/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-36%20Passed-10B981?logo=pytest&logoColor=white)](tests/)
[![Crypto](https://img.shields.io/badge/Vault-AES--256--GCM%20%2B%20SHA--256%20Chain-7C3AED)](#production-grade-hardening-v40)
[![Compliance](https://img.shields.io/badge/Compliance-Q%C4%90%202345%20%7C%20N%C4%90%2013%20%7C%20PCRT%2014%2F2022-0284C7)](#tuân-thủ-pháp-lý-việt-nam)
[![Live Demo](https://img.shields.io/badge/Web%20Demo-GitHub%20Pages-059669?logo=githubpages&logoColor=white)](https://mkii3184.github.io/GraphShield/)

> **Nền tảng Middleware An ninh Tài chính Thời gian thực đạt chuẩn Production**  
> **Live Web Demo (GitHub Pages):** 👉 **[https://mkii3184.github.io/GraphShield/](https://mkii3184.github.io/GraphShield/)**  
> **Cẩm nang Tự học Toàn tập (Zero-to-Mastery):** 👉 **[`docs/handbook/README.md`](docs/handbook/README.md)** · **Bản Word (.docx):** [`docs/GraphShield_Technical_Handbook.docx`](docs/GraphShield_Technical_Handbook.docx)  
> **Báo cáo Cuối kỳ (.docx):** [`docs/GraphShield_Final_Project_Report.docx`](docs/GraphShield_Final_Project_Report.docx) · **Slide Thuyết trình (.pptx):** [`docs/GraphShield_Final_Presentation.pptx`](docs/GraphShield_Final_Presentation.pptx)

---

## 📚 Bộ Tài Liệu Tự Học Toàn Tập (Từ Nghiệp Vụ Tới Tech & Code)

Dành cho người mới muốn hiểu thấu toàn bộ dự án từ con số 0 (Nghiệp vụ ngân hàng → Pháp lý VN → Thuật toán đồ thị & ML → Bảo mật Production → Giải phẫu từng hàm code → 15 câu hỏi bảo vệ Hội đồng):

| Phần | Tài liệu | Nội dung trọng tâm |
| :---: | :--- | :--- |
| **0** | [`docs/handbook/README.md`](docs/handbook/README.md) | Hiểu GraphShield trong 60 giây, lộ trình đọc & **Từ điển 28 thuật ngữ bình dân** |
| **1** | [`01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md`](docs/handbook/01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md) | Luồng tiền VietQR/NAPAS, SLA 100ms, QĐ 2345, Smurfing, bùng nổ SQL `SELF-JOIN`, NĐ 13, Luật PCRT |
| **2** | [`02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md`](docs/handbook/02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md) | 4 thuật toán đồ thị (Smurfing 2-hop, Tarjan lặp, `bisect_left` Drain Velocity, Composite Score + `IsolationForest`) **tính tay từng con số** |
| **3** | [`03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md`](docs/handbook/03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md) | 10 lớp giáp Production v4.0: AES-256-GCM + AAD, SHA-256 Audit Chain, SQLite WAL, Idempotency, HS256 JWT RBAC, RLock, Circuit Breaker, Docker & CI |
| **4** | [`04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md`](docs/handbook/04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md) | Bản đồ phụ thuộc & giải phẫu chi tiết 12 module `graphshield/*`, `app.py`, `wsgi.py`, `templates/index.html` (`LocalEngine`) & **đủ 36 test cases** |
| **5** | [`05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md`](docs/handbook/05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md) | Truy vết từng miligiây **3 luồng bấm nút End-to-End** + **15 Câu Hỏi – Đáp Phản Biện Hội Đồng** + Checklist demo 3 phút |
| **📘** | [`docs/GraphShield_Technical_Handbook.docx`](docs/GraphShield_Technical_Handbook.docx) | **Sách Word hoàn chỉnh** biên dịch tự động từ 6 phần trên kèm đủ 5 biểu đồ kỹ thuật (`scripts/build_handbook_docx.py`) |

---

## 🎯 Bài toán & Giải pháp Đột phá

Sau **Quyết định 2345/QĐ-NHNN** (bắt buộc xác thực sinh trắc học gắn chip cho giao dịch $> 10$ triệu VND), tội phạm tài chính đã chuyển sang thủ đoạn **Smurfing** (băm nhỏ tiền thành các lệnh $8.5 - 9.9$ triệu VND đẩy qua mạng lưới **tài khoản rác – Mule Accounts**) và **Rửa tiền vòng tròn liên ngân hàng** ($A \to B \to C \to D \to A$), sau đó rút sạch tại ATM trong **60–180 giây**.

**GraphShield v4.0** giải quyết triệt để điểm mù `SELF-JOIN` của SQL RDBMS bằng **Đồ thị Có hướng theo Thời gian đa luồng (`TemporalTransactionGraph`)** kết hợp **Học máy không giám sát (`IsolationForest`)**:

1. **Smurfing Fan-out $\to$ Fan-in Detection:** Truy vết 2-hop bắt trọn mô hình phân tán tiền dưới ngưỡng 10 triệu qua $\ge 3$ tài khoản mới lập ($< 14$ ngày) rồi gom về trùm ATM với bảo toàn luồng $\ge 80\%$ (đồng thời gán `PROTECTIVE_HOLD` bảo vệ nạn nhân).
2. **Iterative Tarjan's SCC & Cycle Detection ($\mathcal{O}(|V| + |E|)$):** Hiện thực Tarjan bằng **ngăn xếp tường minh (không đệ quy)** — miễn nhiễm hoàn toàn lỗi `RecursionError` ngay cả trên chu trình sâu **2.500+ tầng**.
3. **Drain Velocity & Merchant Whitelist Guard:** Tối ưu `Holding Time` bằng tìm kiếm nhị phân `bisect_left`, đảm bảo **0.0% False Positive** trên các chuỗi bán lẻ hợp lệ (Highlands Coffee, WinMart+...).
4. **Explainable Composite Risk Score + IsolationForest ML:** Công thức minh bạch $0.40 \cdot S_{\text{Pattern}} + 0.25 \cdot S_{\text{KYC}} + 0.20 \cdot S_{\text{Velocity}} + 0.15 \cdot S_{\text{Centrality}}$ kèm xác suất dị biệt ML.

---

## 🏭 Production-Grade Hardening (v4.0)

| Trụ cột Production | Hiện thực hóa kỹ thuật trong Repository |
| :--- | :--- |
| **Mã hóa Dữ liệu Tĩnh (PCI-DSS / NĐ 13)** | [`graphshield/privacy.py`](graphshield/privacy.py): Mã hóa PII bằng **AES-256-GCM** (khóa 256-bit dẫn xuất PBKDF2-HMAC-SHA256, nonce 96-bit ngẫu nhiên + AAD chống tráo bản ghi) + băm 1 chiều Salted HMAC-SHA256. |
| **Sổ cái Kiểm toán Chống giả mạo** | [`graphshield/storage.py`](graphshield/storage.py): **SQLite WAL Durable Persistence** + **SHA-256 Hash-Chained Audit Ledger** (`prev_hash → entry_hash`). Endpoint `GET /api/v1/audit/verify` phát hiện tức thì mọi hành vi chỉnh sửa 1 bit trong CSDL. |
| **Bảo mật API & Phân quyền RBAC** | [`graphshield/security.py`](graphshield/security.py) & [`graphshield/schemas.py`](graphshield/schemas.py): **HS256 JWT** & **`X-API-Key` RBAC** 4 vai trò (`CORE_GATEWAY`, `SOC_ANALYST`, `AML_COMPLIANCE_OFFICER`, `NHNN_AUDITOR`), xác thực **Pydantic v2** trả lỗi chuẩn **RFC 7807**, điện mật phong tỏa NAPAS ký số **HMAC-SHA256**. |
| **Đa luồng, Giới hạn RAM & Chống sập** | [`graphshield/engine.py`](graphshield/engine.py) & [`graphshield/resilience.py`](graphshield/resilience.py): Khóa **`threading.RLock`** (kiểm chứng 16 luồng đồng thời), **Bounded-Memory Compaction** tự dọn cạnh hết hạn, **Rate Limiter (`HTTP 429`)**, **Core Banking SLA Circuit Breaker** (`CLOSED → OPEN → HALF_OPEN`). |
| **Observability, OpenAPI & STR** | **Prometheus `/metrics`**, Kubernetes **`/healthz` & `/readyz`**, **OpenAPI 3.1 Swagger UI (`/api/docs`)**, Structured JSON Logging kèm `X-Request-ID`, và xuất **Hồ sơ STR (`/api/v1/compliance/str-report`)** theo Luật PCRT 14/2022/QH15. |
| **Container & CI/CD Tự động** | [`Dockerfile`](Dockerfile) (non-root `gunicorn` + `HEALTHCHECK`), [`docker-compose.yml`](docker-compose.yml) (API + Prometheus), [`wsgi.py`](wsgi.py), và **GitHub Actions CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) kiểm thử tự động 36 test cases trên Python 3.11 & 3.12. |

---

## 🏗️ Kiến trúc Hệ thống 4 Tầng

![System Architecture](docs/diagrams/system_architecture.png)

---

## 📊 Kết quả Thực nghiệm (5.000 Giao dịch Mô phỏng VietQR / NAPAS 24/7)

Kết quả đo tái lập từ [`benchmarks/benchmark_graph_vs_sql.py`](benchmarks/benchmark_graph_vs_sql.py) trên [`data/simulated_vietqr_napas_5000.csv`](data/simulated_vietqr_napas_5000.csv):

| Chỉ số đánh giá | SQL RDBMS (Self-JOIN) | **GraphShield v4.0** | Ghi chú |
| :--- | :---: | :---: | :--- |
| **Truy vết 2-Hop** | 3.89 ms | **0.83 ms** | Nhanh hơn **4.7x** |
| **Truy vết 3-Hop** | 17.05 ms | **2.99 ms** | Nhanh hơn **5.7x** |
| **Truy vết 4-Hop** | 49.55 ms | **11.97 ms** | Nhanh hơn **4.1x** |
| **Truy vết 5-Hop** | 94.64 ms (sát trần SLA) | **12.22 ms** | Nhanh hơn **7.7x** (dưới SLA 100ms) |
| **Ingestion Throughput** | — | **111,914.7 TPS** | Nạp cạnh đồ thị đa luồng |
| **Precision / Recall / F1** | — | **100.0% / 100.0% / 100.0%** | TP=115, FP=0, FN=0, TN=610 |
| **Merchant Whitelist FPR** | — | **0.0% (0/10 bị chặn nhầm)** | Miễn nhiễm False Positive |
| **Deep Cycle Resilience** | Stack/Join Explosion | **2.500-Hop Passed** | Tarjan lặp (Zero RecursionError) |

![SQL vs GraphShield Latency](docs/diagrams/latency_graph_vs_sql.png)

---

## 🚀 Hướng dẫn Khởi chạy & Triển khai (Quick Start & Production Deploy)

### 1. Chạy Production Server nội bộ (WSGI đa luồng, không cảnh báo dev)
```bash
git clone https://github.com/MKII3184/GraphShield.git
cd GraphShield
pip install -r requirements.txt
cp .env.example .env
python wsgi.py
```
* **SOC Dashboard:** `http://127.0.0.1:5000`
* **Interactive Swagger OpenAPI 3.1 Docs:** `http://127.0.0.1:5000/api/docs`
* **Prometheus Metrics:** `http://127.0.0.1:5000/metrics`
* **Readiness Probe:** `http://127.0.0.1:5000/readyz`

### 2. Triển khai Container Production (Docker Compose: Gunicorn API + Prometheus)
```bash
docker compose up --build -d
# GraphShield API: http://localhost:5000   |   Prometheus UI: http://localhost:9090
```

### 3. Trải nghiệm ngay trên trình duyệt (GitHub Pages — 0 cài đặt)
👉 **[https://mkii3184.github.io/GraphShield/](https://mkii3184.github.io/GraphShield/)**

### 4. Chạy bộ 36 Kiểm thử Tự động & Benchmark Thực nghiệm
```bash
python -m pytest -v
python benchmarks/benchmark_graph_vs_sql.py
```

---

## 🔌 Danh mục REST API v1 Chính

| Method | Endpoint | Quyền RBAC | Chức năng |
| :---: | :--- | :---: | :--- |
| `GET` | `/healthz` · `/readyz` | Public | Kubernetes Liveness & Readiness Probes (WAL DB, AES-GCM, Circuit Breaker) |
| `GET` | `/metrics` | Public | Prometheus Metrics Exposition (`text/plain; version=0.0.4`) |
| `GET` | `/api/docs` · `/api/openapi.json` | Public | Interactive Swagger UI & OpenAPI 3.1.0 Spec |
| `POST` | `/api/v1/auth/session` | Public (Demo) | Cấp phát HS256 JWT theo vai trò (`SOC_ANALYST`, `AML_COMPLIANCE_OFFICER`, `NHNN_AUDITOR`) |
| `POST` | `/api/v1/transactions` | `tx:ingest` | Tiêm giao dịch VietQR/NAPAS (Pydantic v2 + `Idempotency-Key` + Circuit Breaker) |
| `POST` | `/api/v1/freeze` | `account:freeze` | Khóa khẩn cấp tài khoản/mạng lưới mule kèm điện mật ký số HMAC-SHA256 |
| `POST` | `/api/v1/privacy/reveal` | `vault:reveal` | Giải mã AES-256-GCM Privacy Vault (chỉ `AML_COMPLIANCE_OFFICER` / `NHNN_AUDITOR`) |
| `GET` | `/api/v1/audit/verify` | `audit:read` | Xác thực mật mã toàn vẹn chuỗi SHA-256 Audit Ledger từ Genesis đến Tip |
| `GET` | `/api/v1/compliance/str-report` | `compliance:str` | Xuất Hồ sơ Giao dịch Đáng ngờ (STR) theo Luật PCRT 14/2022/QH15 |

---

## ⚖️ Tuân thủ Pháp lý Việt Nam
* **Quyết định 2345/QĐ-NHNN:** Nhận diện hành vi chia nhỏ né ngưỡng 10 triệu VND, kiểm tra `VERIFIED_CHIP` và điện mật khóa khẩn cấp Điều 11.
* **Nghị định 13/2023/NĐ-CP & PCI-DSS v4.0:** Ẩn danh hóa Salted HMAC-SHA256 + mã hóa tĩnh **AES-256-GCM** kèm AAD binding + phân quyền giải mã RBAC có chuỗi băm kiểm toán SHA-256.
* **Luật Phòng, chống rửa tiền 14/2022/QH15 & Nghị định 53/2022/NĐ-CP:** Triển khai On-Premise / Docker tại lãnh thổ Việt Nam và hỗ trợ xuất hồ sơ STR tự động.
