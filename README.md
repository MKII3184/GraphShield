# 🛡️ GraphShield v3.0 — Real-time AML & Mule Network Graph Intelligence

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Pytest](https://img.shields.io/badge/Tests-18%20Passed-10B981?logo=pytest&logoColor=white)](tests/test_graphshield.py)
[![Compliance](https://img.shields.io/badge/Compliance-Q%C4%90%202345%20%7C%20N%C4%90%2013-0284C7)](#tuân-thủ-pháp-lý-việt-nam)
[![Live Demo](https://img.shields.io/badge/Web%20Demo-GitHub%20Pages-059669?logo=githubpages&logoColor=white)](https://mkii3184.github.io/GraphShield/)

> **Dự án Cuối kỳ Môn Công nghệ Tài chính và Ứng dụng (FinTech Final Project)**  
> **Live Web Demo (Chạy ngay trên trình duyệt):** 👉 **[https://mkii3184.github.io/GraphShield/](https://mkii3184.github.io/GraphShield/)**  
> **Báo cáo Cuối kỳ (.docx):** [`docs/GraphShield_Final_Project_Report.docx`](docs/GraphShield_Final_Project_Report.docx) | **Slide Thuyết trình (.pptx):** [`docs/GraphShield_Final_Presentation.pptx`](docs/GraphShield_Final_Presentation.pptx)

---

## 🎯 Bài toán & Giải pháp đột phá

Sau khi **Quyết định 2345/QĐ-NHNN** có hiệu lực (bắt buộc xác thực sinh trắc học khuôn mặt gắn chip cho giao dịch $> 10$ triệu VND), tội phạm tài chính đã chuyển sang thủ đoạn **Smurfing** (băm nhỏ tiền thành nhiều lệnh $8.5 - 9.9$ triệu VND đẩy qua mạng lưới **tài khoản rác – Mule Accounts**) và **Rửa tiền phân tầng vòng tròn liên ngân hàng** ($A \to B \to C \to D \to A$), sau đó rút sạch tại ATM chỉ trong **60–180 giây**.

**GraphShield** là nền tảng **Core Banking Security Middleware** thay thế truy vấn `SELF-JOIN` chậm chạp của SQL RDBMS bằng **Đồ thị có hướng theo thời gian trong bộ nhớ (Temporal Directed Multi-Graph)** kết hợp Học máy không giám sát (**IsolationForest**):

1. **Smurfing Fan-out $\to$ Fan-in Detection:** Truy vết 2-hop phát hiện mô hình phân tán tiền sát ngưỡng 10 triệu qua $\ge 3$ tài khoản mới lập ($< 14$ ngày) rồi gom về trùm ATM với độ bảo toàn luồng $\ge 80\%$.
2. **Tarjan's SCC & Directed Cycle Detection ($\mathcal{O}(|V| + |E|)$):** Phát hiện chu trình rửa tiền khép kín xuyên ngân hàng với độ hao hụt $< 20\%$ trong vài mili-giây.
3. **Drain Velocity & Merchant Whitelist Guard:** Tính tốc độ xả tiền (`Drain Rate`) và thời gian lưu giữ (`Holding Time`) bằng tìm kiếm nhị phân `bisect_left`, đảm bảo **0.0% False Positive** trên các chuỗi bán lẻ hợp lệ (Highlands Coffee, WinMart+...).
4. **Composite Risk Score + Hybrid IsolationForest ML:** Công thức giải thích được ($0.40 \cdot S_{\text{Pattern}} + 0.25 \cdot S_{\text{KYC}} + 0.20 \cdot S_{\text{Velocity}} + 0.15 \cdot S_{\text{Centrality}}$) kèm xác suất bất thường ML.
5. **Tuân thủ Nghị định 13/2023/NĐ-CP & API Resilience:** Ẩn danh hóa 1 chiều bằng **Salted HMAC-SHA256 (`PrivacyVault`)**, phân quyền giải mã có Audit Log bất biến, và **`Idempotency-Key`** chống nạp trùng giao dịch.

---

## 🏗️ Kiến trúc Hệ thống 4 Tầng

![System Architecture](docs/diagrams/system_architecture.png)

---

## 📊 Kết quả Thực nghiệm (5.000 Giao dịch Mô phỏng VietQR / NAPAS 24/7)

Kết quả đo thực tế tái lập hoàn toàn bằng lệnh `python benchmarks/benchmark_graph_vs_sql.py` trên tập dữ liệu [`data/simulated_vietqr_napas_5000.csv`](data/simulated_vietqr_napas_5000.csv) (725 tài khoản, 12 ngân hàng VN, 15 ổ Smurfing, 10 ổ Circular Layering, 10 chuỗi Merchant Whitelist):

| Chỉ số đánh giá | SQL RDBMS (Self-JOIN) | **GraphShield Engine** | Ghi chú |
| :--- | :---: | :---: | :--- |
| **Truy vết 2-Hop** | 3.89 ms | **0.83 ms** | Nhanh hơn **4.7x** |
| **Truy vết 3-Hop** | 17.05 ms | **2.99 ms** | Nhanh hơn **5.7x** |
| **Truy vết 4-Hop** | 49.55 ms | **11.97 ms** | Nhanh hơn **4.1x** |
| **Truy vết 5-Hop** | 94.64 ms (sát trần SLA) | **12.22 ms** | Nhanh hơn **7.7x** (dưới SLA 100ms) |
| **Ingestion Throughput** | — | **111,914.7 TPS** | Nạp cạnh đồ thị bộ nhớ |
| **Precision / Recall / F1** | — | **100.0% / 100.0% / 100.0%** | TP=115, FP=0, FN=0, TN=610 |
| **Merchant Whitelist FPR** | — | **0.0% (0/10 bị chặn nhầm)** | Miễn nhiễm False Positive |

![SQL vs GraphShield Latency](docs/diagrams/latency_graph_vs_sql.png)

---

## 🚀 Hướng dẫn Khởi chạy Nhanh (Quick Start)

### Cách 1: Trải nghiệm ngay trên trình duyệt (Không cần cài đặt)
* Truy cập trực tiếp Live Web Demo: **[https://mkii3184.github.io/GraphShield/](https://mkii3184.github.io/GraphShield/)**
* Hoặc mở trực tiếp file [`index.html`](index.html) trên Chrome / Edge (tích hợp sẵn động cơ trình duyệt độc lập).

### Cách 2: Chạy Full Python Flask Backend + Live Graph Engine (Khuyên dùng khi bảo vệ)
```bash
git clone https://github.com/MKII3184/GraphShield.git
cd GraphShield
pip install -r requirements.txt
python app.py
```
Mở trình duyệt tại **`http://127.0.0.1:5000`** — thanh tiêu đề sẽ hiển thị huy hiệu xanh **`LIVE PYTHON ENGINE`**.

### Cách 3: Chạy Kiểm thử tự động & Tái lập Thực nghiệm Benchmark
```bash
# Chạy toàn bộ 18 test cases (thuật toán đồ thị, NĐ13 Vault, Idempotency, Flask API)
python -m pytest -v

# Sinh lại tập dữ liệu 5.000 giao dịch và chạy Benchmark SQL RDBMS vs GraphShield
python benchmarks/benchmark_graph_vs_sql.py

# Sinh lại 5 biểu đồ độ phân giải cao, file Báo cáo Word (.docx) và Slide PowerPoint (.pptx)
python scripts/generate_diagrams.py
python scripts/build_report_docx.py
python scripts/build_slides_pptx.py
```

---

## 📂 Cấu trúc Thư mục Dự án

```text
GraphShield/
├── app.py                                    # Máy chủ REST API Flask kết nối động cơ lõi
├── index.html                                # Giao diện SOC độc lập (GitHub Pages / Offline)
├── templates/index.html                      # Giao diện SOC đồng nhất khi chạy qua Flask
├── requirements.txt                          # Danh sách thư viện Python
├── graphshield/
│   ├── models.py                             # Dataclasses: AccountNode, TransactionEdge, RiskBreakdown
│   ├── privacy.py                            # PrivacyVault (HMAC-SHA256 NĐ 13) & IdempotencyStore
│   ├── engine.py                             # TemporalTransactionGraph (Fan-out/in, Tarjan, Drain, IsoForest)
│   ├── scenarios.py                          # 4 kịch bản demo trực quan (Normal, Smurfing, Cycle, Whitelist)
│   └── dataset.py                            # Bộ sinh 5.000 giao dịch liên ngân hàng VietQR / NAPAS 24/7
├── data/simulated_vietqr_napas_5000.csv      # Tập dữ liệu mô phỏng có nhãn gian lận chuẩn
├── benchmarks/
│   ├── benchmark_graph_vs_sql.py             # Script so sánh độ trễ SQL vs Graph & Confusion Matrix
│   └── benchmark_results.json                # Kết quả đo thực nghiệm chuẩn hóa
├── scripts/
│   ├── generate_diagrams.py                  # Sinh 5 sơ đồ & biểu đồ độ phân giải cao (220 DPI)
│   ├── build_report_docx.py                  # Sinh Báo cáo cuối kỳ Microsoft Word (.docx)
│   └── build_slides_pptx.py                  # Sinh 12 Slide thuyết trình PowerPoint (.pptx)
├── docs/
│   ├── diagrams/*.png                        # 5 sơ đồ kiến trúc, quy trình & biểu đồ thực nghiệm
│   ├── GraphShield_Final_Project_Report.docx # Báo cáo cuối kỳ hoàn chỉnh (15–20 trang)
│   └── GraphShield_Final_Presentation.pptx   # Bộ 12 Slide thuyết trình kèm Speaker Notes
├── tests/test_graphshield.py                 # 18 Unit & API Integration Tests (pytest)
├── PROJECT_REPORT_GRAPHIELD.md               # Toàn văn báo cáo cuối kỳ 11 chương (Markdown + Mermaid)
└── PRESENTATION_SLIDES_AND_SCRIPT.md         # Dàn bài 12 Slide, kịch bản nói 12 phút & 6 câu hỏi Q&A
```

---

## 🔌 Đặc tả REST API chính

| Method | Endpoint | Mô tả |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Kiểm tra trạng thái hoạt động & tuân thủ của động cơ |
| `GET` | `/api/scenario/<name>?masked=true\|false` | Nạp 1 trong 4 kịch bản (`normal`, `smurfing`, `circular`, `merchant_whitelist`) |
| `GET` | `/api/graph?masked=true\|false` | Lấy trạng thái đồ thị hiện tại & bật/tắt ẩn danh NĐ 13 |
| `POST` | `/api/transactions` | Tiêm giao dịch mới (hỗ trợ Header `Idempotency-Key` chống lặp) |
| `POST` | `/api/freeze` | Phong tỏa đơn lẻ hoặc khóa khẩn cấp toàn bộ mạng lưới mule (`NAPAS-FRZ-*`) |
| `POST` | `/api/privacy/reveal` | Giải mã danh tính gốc từ Privacy Vault cho Cán bộ AML (có Audit Log) |
| `GET` | `/api/benchmark` | Trả số liệu thực nghiệm SQL RDBMS vs GraphShield |

---

## ⚖️ Tuân thủ Pháp lý Việt Nam
* **Quyết định 2345/QĐ-NHNN:** Nhận diện hành vi chia nhỏ giao dịch dưới ngưỡng 10 triệu VND, kiểm tra cờ eKYC gắn chip (`VERIFIED_CHIP`) và kích hoạt khóa khẩn cấp theo Điều 11.
* **Nghị định 13/2023/NĐ-CP:** Ẩn danh hóa một chiều bằng Salted HMAC-SHA256 trước khi hiển thị cho chuyên viên SOC; phân quyền giải mã có lưu nhật ký kiểm toán.
* **Luật Phòng, chống rửa tiền số 14/2022/QH15 & Nghị định 53/2022/NĐ-CP:** Lưu trữ dữ liệu tại lãnh thổ Việt Nam và xuất chứng cứ đồ thị hỗ trợ báo cáo giao dịch đáng ngờ (STR).
