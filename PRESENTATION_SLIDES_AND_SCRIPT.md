# KỊCH BẢN THUYẾT TRÌNH & HƯỚNG DẪN BẢO VỆ DỰ ÁN GRAPHIELD (12 SLIDE · 12–15 PHÚT)

* **File Slide PowerPoint chính thức:** `docs/GraphShield_Final_Presentation.pptx`
* **Báo cáo Word chính thức:** `docs/GraphShield_Final_Project_Report.docx`
* **GitHub Repository:** https://github.com/MKII3184/GraphShield
* **Live Web Demo:** https://mkii3184.github.io/GraphShield/

---

## PHẦN 1: DÀN BÀI 12 SLIDE (CHUẨN LUỒNG MỤC 7 ĐỀ CƯƠNG: Problem → Solution → Tech → Demo → Business → Risk → Future)

1. **Slide 1 – Title Slide:** GraphShield – Hệ thống Real-time Graph Intelligence & Hybrid ML phát hiện mạng lưới Tài khoản rác và Smurfing tuân thủ QĐ 2345/QĐ-NHNN & NĐ 13/2023/NĐ-CP.
2. **Slide 2 – Problem Statement (Thực trạng tại Việt Nam):** Kẽ hở hành vi của QĐ 2345 (băm nhỏ tiền 8.5–9.9 triệu, thao túng tâm lý tự quét mặt), chợ đen tài khoản rác, và điểm mù phép `SELF-JOIN` hàm mũ của SQL RDBMS.
3. **Slide 3 – Proposed FinTech Solution (Ý tưởng & 5 Cơ chế lõi):** Chuyển đổi từ giám sát giao dịch rời rạc sang Đồ thị dòng tiền thời gian thực (Fan-out/Fan-in, Tarjan SCC $\mathcal{O}(|V|+|E|)$, Drain Velocity & Merchant Whitelist, Composite + IsolationForest ML, Auto-Freeze).
4. **Slide 4 – Technology Deep Dive (Công nghệ giải quyết bài toán):** Vì sao chọn In-Memory Graph + Tarjan DFS + IsolationForest + `Idempotency-Key` + Salted HMAC-SHA256 Privacy Vault.
5. **Slide 5 – System Architecture (Kiến trúc 4 tầng):** Nhúng sơ đồ `docs/diagrams/system_architecture.png` minh họa tách biệt luồng hạch toán Core Banking khỏi luồng giám sát bất đồng bộ.
6. **Slide 6 – Business Process & Decision Matrix:** Nhúng sơ đồ `docs/diagrams/business_process_flow.png` trình bày 4 nhánh quyết định (`ALLOW`, `CHALLENGE_BIOMETRIC`, `PROTECTIVE_HOLD`, `BLOCK_AND_FREEZE`).
7. **Slide 7 – LIVE DEMO (4 Kịch bản + Tiêm giao dịch + Ẩn danh NĐ 13):** Hướng dẫn trình diễn trực tiếp trên `http://127.0.0.1:5000` (hoặc GitHub Pages) với đồ thị tĩnh không rung lắc.
8. **Slide 8 – Empirical Benchmark: Độ trễ SQL vs GraphShield:** Nhúng biểu đồ `docs/diagrams/latency_graph_vs_sql.png` (5-hop: SQL `94.64 ms` vs GraphShield `12.22 ms` — nhanh hơn **7.7x**; Ingestion **111.914 TPS**).
9. **Slide 9 – Detection Accuracy & Risk Explainability:** Nhúng `docs/diagrams/detection_accuracy_metrics.png` & `risk_score_decomposition.png` (**100% Precision/Recall/F1** trên 5.000 GD, **0.0% FPR** trên 10 chuỗi Merchant).
10. **Slide 10 – Business Model Canvas & Lộ trình thương mại hóa:** Mô hình B2B SaaS & On-Premise License cho Ngân hàng thương mại, Ví điện tử và NAPAS; lộ trình 3 giai đoạn qua Sandbox NHNN.
11. **Slide 11 – Security, Risk & Legal Compliance:** Tuân thủ trọn gói QĐ 2345/QĐ-NHNN, Nghị định 13/2023/NĐ-CP, Luật PCRT 14/2022/QH15, Nghị định 53/2022/NĐ-CP và ma trận quản trị rủi ro.
12. **Slide 12 – Conclusion & Future Work:** Tổng kết kết quả (**36/36 pytest passed**, AES-256-GCM Vault, SHA-256 Audit Chain, Docker + Prometheus + GitHub Actions CI) và định hướng tương lai (Temporal GNN, Federated Graph Learning liên ngân hàng, Behavioral Biometrics).

---

## PHẦN 2: KỊCH BẢN THUYẾT TRÌNH TỪNG PHÚT (12–13 PHÚT)

* **Phút 00:00 – 02:00 (Slide 1–2): Mở đầu & Nỗi đau thực tế**
  > *"Kính thưa thầy cô và các bạn. Từ ngày 01/07/2024, Quyết định 2345 của Ngân hàng Nhà nước đã bắt buộc quét khuôn mặt CCCD gắn chip cho giao dịch trên 10 triệu đồng. Thế nhưng tội phạm công nghệ cao không hề dừng lại: chúng thu mua hàng trăm tài khoản rác mới mở và thực hiện thủ đoạn **Smurfing** — băm nhỏ khoản tiền lừa đảo thành nhiều lệnh từ 9.2 đến 9.8 triệu đồng ngay dưới ngưỡng 10 triệu, rồi dồn về 1 tài khoản trùm rút sạch tại ATM chỉ trong 2 phút.
  > Nhìn từng giao dịch đơn lẻ trong bảng SQL truyền thống, mọi lệnh 9.5 triệu đều 'hợp lệ'. Còn nếu dùng SQL `SELF-JOIN` 5 tầng để truy vết luồng tiền thì độ trễ bùng nổ theo hàm mũ — khi hệ thống báo động thì tiền đã biến mất. Đó là lý do nhóm chúng em xây dựng **GraphShield**."*

* **Phút 02:00 – 05:00 (Slide 3–6): Giải pháp, 5 Cơ chế kỹ thuật & Kiến trúc**
  > *"GraphShield mô hình hóa dòng tiền VietQR và NAPAS 24/7 thành **Đồ thị có hướng theo thời gian trong bộ nhớ** với cửa sổ trượt 300 giây, vận hành trên 5 cơ chế thực chiến:
  > 1. **Fan-out sang Fan-in:** Bắt trọn mô hình 1 nạn nhân chuyển nhiều món dưới 10 triệu sang $\ge 3$ tài khoản rác mới lập rồi dồn về 1 trùm ATM với tỷ lệ bảo toàn dòng tiền trên 80%.
  > 2. **Thuật toán Tarjan's SCC:** Quét toàn bộ đồ thị trong thời gian tuyến tính $\mathcal{O}(|V| + |E|)$ để phát hiện các chu trình rửa tiền xoay vòng qua 4–5 ngân hàng.
  > 3. **Động học dòng tiền & Merchant Whitelist:** Phân biệt rạch ròi tài khoản rác (xả >90% tiền chỉ sau dưới 180 giây) với các chuỗi cửa hàng hợp lệ như Highlands Coffee (Drain Rate = 0%, có eKYC Doanh nghiệp).
  > 4. **Composite Risk Score kết hợp IsolationForest ML:** Minh bạch 4 trọng số (40% Mẫu đồ thị, 25% KYC QĐ 2345, 20% Tốc độ xả tiền, 15% Độ trung tâm) cùng xác suất bất thường của Học máy không giám sát.
  > 5. **Kiến trúc bất đồng bộ & Bảo vệ dữ liệu NĐ 13:** Tách luồng phân tích khỏi sổ cái Core Banking để không bao giờ gây trễ chuyển tiền, dùng `Idempotency-Key` chống lặp bản tin và băm Salted HMAC-SHA256 ẩn danh khách hàng."*

* **Phút 05:00 – 09:00 (Slide 7): LIVE DEMO (Cao trào ăn điểm 10)**
  > *(Mở trình duyệt tại `http://127.0.0.1:5000` — lưu ý chỉ rõ huy hiệu `LIVE PYTHON ENGINE` và đồ thị hoàn toàn tĩnh, rõ nét)*
  > 1. **Kịch bản 1 (`VietQR Thường Ngày`):** *"Các nút xanh lá, điểm rủi ro chỉ 5–14/100, quyết định ALLOW."*
  > 2. **Kịch bản 2 (`Smurfing Né QĐ 2345`):** *"Nạn nhân Đặng Thu Hoa bị thao túng chuyển 4 lệnh 9.2–9.8 triệu vào 4 tài khoản rác mới mở 2–5 ngày, rồi gom về MASTER_ATM trong 95 giây. Nhấp vào `MULE_1`: bảng bên phải hiện rõ 4 thanh phân rã điểm rủi ro tổng `94/100`, Drain Rate `99.5%`, Holding Time `62s`, IsolationForest `65%`. Đáng chú ý, tài khoản nạn nhân chỉ bị `PROTECTIVE_HOLD` để bảo vệ chứ không bị khóa oan như tội phạm."*
  > 3. **Thao tác `Ẩn danh NĐ 13: ON` & Công tắc `JWT RBAC`:** *"Khi bật công tắc tuân thủ Nghị định 13, toàn bộ STK lập tức biến thành mã băm `hash_...` và lưu mã hóa tĩnh bằng AES-256-GCM trong SQLite WAL. Nếu chuyển vai trò JWT sang `SOC_ANALYST` rồi bấm `Giải mã Vault`, server trả ngay **`HTTP 403 Forbidden`** và ghi sự kiện từ chối vào Chuỗi Hash Audit SHA-256! Chỉ khi chuyển sang `AML_OFFICER`, hệ thống mới giải mã thành công và bấm `Xác thực Chuỗi Hash SHA-256` xác nhận 100% nguyên vẹn chưa bị can thiệp."*
  > 4. **Thao tác `Giả lập GD` & `Xuất STR` + `OpenAPI`:** *"Em tiêm trực tiếp tài khoản rác `MULE_5` nhận 9.6 triệu -> Pydantic v2 kiểm định và đồ thị cập nhật dưới 15ms; gửi lặp cùng Idempotency-Key sẽ bị chặn. Ngoài ra có nút **Xuất STR** xuất hồ sơ Luật PCRT 14/2022 và trang **OpenAPI 3.1 Swagger (`/api/docs`)** cùng **Prometheus `/metrics`** sẵn sàng kết nối hạ tầng ngân hàng."*
  > 5. **Kịch bản 4 (`Merchant Whitelist`) & `KHÓA KHẨN CẤP MULE`:** *"Sang kịch bản 4: Highlands Coffee nhận 8 lượt VietQR kể cả đơn 9.5 triệu vẫn giữ Risk `5/100` (0% chặn nhầm). Quay lại Smurfing và bấm **KHÓA KHẨN CẤP MULE**: hệ thống xuất biên bản điện mật `NAPAS-FRZ-...`, đóng băng 5 tài khoản rác/trùm và bảo toàn 38.100.000đ."*

* **Phút 09:00 – 12:30 (Slide 8–12): Thực nghiệm, Business Model, Pháp lý & Kết luận**
  > *"Trên tập 5.000 giao dịch liên ngân hàng mô phỏng, truy vấn 5-hop của SQL RDBMS tăng vọt lên 94.64 ms (tiệm cận ngưỡng SLA 100 ms), trong khi GraphShield chỉ mất **12.22 ms** — nhanh hơn **7.7 lần**, đạt tốc độ nạp **111.914 TPS**, **100% Precision/Recall/F1** và **0% False Positive** trên toàn bộ 10 chuỗi bán lẻ. Hệ thống đã đạt chuẩn Production với Docker Compose, Prometheus, GitHub Actions CI và vượt qua **36/36 kiểm thử tự động `pytest`** (bao gồm stress test 16 luồng, Tarjan sâu 2.500 tầng, kiểm thử giả mạo AES-256-GCM và chuỗi Audit SHA-256).
  > Về thương mại, GraphShield cung cấp theo mô hình B2B SaaS và On-Premise License tuân thủ tuyệt đối Nghị định 53 về lưu trữ dữ liệu tại Việt Nam. Xin cảm ơn thầy cô và mời thầy cô đặt câu hỏi phản biện!"*

---

## PHẦN 3: BỘ 6 CÂU HỎI PHẢN BIỆN HÓC BÚA & ĐÁP ÁN CHUẨN ĐIỂM 10

### ❓ Câu 1: "Tại sao phải dùng Đồ thị (Graph) thay vì SQL Database hoặc XGBoost/Random Forest thông thường?"
> *"Dạ thưa thầy/cô, SQL và các mô hình ML dạng bảng nhìn từng giao dịch tách rời. Với thủ đoạn Smurfing chia nhỏ 9.5 triệu dưới ngưỡng QĐ 2345, từng dòng dữ liệu đơn lẻ đều trông hoàn toàn hợp lệ. Chỉ khi dựng Đồ thị, ta mới thấy cấu trúc liên kết đa tầng (1 nguồn $\to$ 4 nhánh $\to$ 1 đích trong 2 phút). Hơn nữa, thực nghiệm của nhóm chứng minh ngay trên 5.000 giao dịch, phép `SELF-JOIN` 5 tầng của SQL đã vọt lên `94.64 ms`, còn GraphShield dùng Tarjan $\mathcal{O}(|V|+|E|)$ chỉ mất `12.22 ms` (nhanh hơn 7.7 lần)."*

### ❓ Câu 2: "Làm sao tránh khóa nhầm (False Positive) các quán cafe, siêu thị lớn nhận hàng trăm mã VietQR mỗi ngày?"
> *"Dạ nhóm đã cài đặt và demo trực tiếp Kịch bản 4 (Merchant Whitelist) kèm kiểm chứng 0.0% FPR trên 10 chuỗi bán lẻ (Highlands, WinMart+, Long Châu...) nhờ 3 lớp phân biệt: (1) Định danh `ENTERPRISE` gắn Mã số thuế và thâm niên $\ge 180$ ngày; (2) Động học dòng tiền: cửa hàng nhận tiền tích lũy nên `Drain Rate` gần 0%, khác hẳn tài khoản rác xả >95% số dư sau 60–120 giây; (3) Danh sách Whitelist ưu tiên trong động cơ."*

### ❓ Câu 3: "Đưa dữ liệu giao dịch khách hàng lên đồ thị phân tích có vi phạm Nghị định 13/2023/NĐ-CP về Bảo vệ dữ liệu cá nhân không?"
> *"Dạ không ạ. Nhóm đã hiện thực hóa trực tiếp mô-đun `PrivacyVault` dùng thuật toán băm một chiều **Salted HMAC-SHA256**. Toàn bộ số tài khoản biến thành chuỗi `hash_xxx` trước khi đưa vào đồ thị SOC. Chỉ Cán bộ Tuân thủ có phân quyền (`AML_COMPLIANCE_OFFICER`) mới được giải mã ngược từ Vault để lập báo cáo gửi NHNN, và mọi thao tác giải mã đều bị khóa cứng trong `Audit Trail`."*

### ❓ Câu 4: "Nếu mạng di động chập chờn khiến app ngân hàng gửi trùng một giao dịch 3 lần, hệ thống có tưởng nhầm là Smurfing không?"
> *"Dạ nhóm đã xử lý bài toán này bằng **`Idempotency-Key` TTL Cache** ngay tại API Gateway (`graphshield/privacy.py`). Khi bản tin trùng Key được gửi lại, hệ thống chặn không chèn thêm cạnh vào đồ thị, trả về kết quả từ bộ nhớ đệm và ghi nhận sự kiện `IDEMPOTENCY_DUPLICATE_BLOCKED` — đã có test case tự động chứng minh trong `pytest`."*

### ❓ Câu 5: "Nếu GraphShield bị lỗi hoặc quá tải dịp Tết thì có làm tắc hệ thống chuyển tiền của ngân hàng không?"
> *"Dạ không ạ, vì GraphShield chạy theo kiến trúc **Bất đồng bộ (Asynchronous Event-Driven)** tách biệt với Core Banking Ledger, kết hợp cơ chế **Circuit Breaker (Fail-Open cho giao dịch nhỏ)** và **Sliding Time Window (300s)** tự động dọn cạnh cũ để RAM không bao giờ bị tràn."*

### ❓ Câu 6: "Bọn tội phạm có thể lách hệ thống bằng cách 'ủ đông' tiền 3 ngày mới rút, hoặc băm nhỏ hơn nữa xuống 4–5 triệu không?"
> *"Dạ đây chính là phần Hạn chế & Hướng phát triển mà nhóm phân tích ở Chương 10. Thứ nhất, nếu kẻ gian ủ tiền 3 ngày thì nạn nhân thường đã kịp phát hiện và báo ngân hàng phong tỏa. Thứ hai, để bắt các thủ đoạn biến hóa phức tạp hơn (nhiều ngày, nhiều mức tiền), giai đoạn tiếp theo nhóm đề xuất nâng cấp tầng ML từ IsolationForest lên **Temporal Graph Neural Networks (TGN)** kết hợp **Federated Graph Learning** giữa các ngân hàng thành viên NAPAS."*
