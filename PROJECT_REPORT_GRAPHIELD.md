# BÁO CÁO DỰ ÁN CUỐI KỲ – MÔN CÔNG NGHỆ TÀI CHÍNH VÀ ỨNG DỤNG (FINTECH)

---

## TÊN ĐỀ TÀI
# GRAPHIELD: HỆ THỐNG REAL-TIME GRAPH INTELLIGENCE & HYBRID ML PHÁT HIỆN MẠNG LƯỚI TÀI KHOẢN RÁC VÀ RỬA TIỀN VI MÔ (SMURFING) TUÂN THỦ QUYẾT ĐỊNH 2345/QĐ-NHNN VÀ NGHỊ ĐỊNH 13/2023/NĐ-CP

* **Học phần:** Công nghệ tài chính và ứng dụng (FinTech – Final Project)
* **GitHub Repository:** https://github.com/MKII3184/GraphShield
* **Live Web Demo (GitHub Pages):** https://mkii3184.github.io/GraphShield/
* **Bản Word chính thức (.docx):** `docs/GraphShield_Final_Project_Report.docx`
* **Slide thuyết trình (.pptx):** `docs/GraphShield_Final_Presentation.pptx`
* **Đối tượng ứng dụng:** Core Banking Middleware, Hệ thống giám sát giao dịch số (FDS/AML), Mạng lưới chuyển mạch liên ngân hàng (NAPAS 24/7)

---

## MỤC LỤC BÁO CÁO

1. [Introduction (Giới thiệu)](#1-introduction-giới-thiệu)
2. [Problem Statement (Bài toán thực tế tại Việt Nam)](#2-problem-statement-bài-toán-thực-tế-tại-việt-nam)
3. [Proposed FinTech Solution (Giải pháp FinTech đề xuất – GraphShield)](#3-proposed-fintech-solution-giải-pháp-fintech-đề-xuất--graphshield)
4. [Related Technologies (Công nghệ liên quan & Cơ chế giải quyết bài toán tài chính)](#4-related-technologies-công-nghệ-liên-quan--cơ-chế-giải-quyết-bài-toán-tài-chính)
5. [System Design (Thiết kế hệ thống toàn diện: Kiến trúc, Use Case, Quy trình, DFD, CSDL, UI)](#5-system-design-thiết-kế-hệ-thống-toàn-diện)
6. [Implementation & Prototype (Hiện thực hóa, API & 4 Kịch bản Demo)](#6-implementation--prototype-hiện-thực-hóa-api--4-kịch-bản-demo)
7. [Business Model (Mô hình kinh doanh & Business Model Canvas)](#7-business-model-mô-hình-kinh-doanh--business-model-canvas)
8. [Security, Risk and Regulation (An ninh, Rủi ro & Khung pháp lý Việt Nam)](#8-security-risk-and-regulation-an-ninh-rủi-ro--khung-pháp-lý-việt-nam)
9. [Evaluation & Discussion (Đánh giá thực nghiệm trên 5.000 giao dịch & Thảo luận)](#9-evaluation--discussion-đánh-giá-thực-nghiệm--thảo-luận)
10. [Conclusion and Future Work (Kết luận, Hạn chế & Hướng phát triển)](#10-conclusion-and-future-work-kết-luận-hạn-chế--hướng-phát-triển)
11. [References (Tài liệu tham khảo)](#11-references-tài-liệu-tham-khảo)

---

## 1. INTRODUCTION (GIỚI THIỆU)

### 1.1. Bối cảnh chuyển đổi số thanh toán tại Việt Nam
Giai đoạn 2022–2026 chứng kiến sự tăng trưởng vượt bậc của thanh toán không dùng tiền mặt tại Việt Nam nhờ sự phổ cập của mã chuẩn **VietQR (EMVCo)**, **Mobile Banking**, ví điện tử và hạ tầng chuyển mạch nhanh **NAPAS 24/7**. Thanh toán tức thời (Real-time Instant Payment) đã rút ngắn thời gian chuyển tiền liên ngân hàng từ nhiều giờ xuống còn dưới 2 giây, đẩy lưu lượng xử lý cao điểm lên hàng chục nghìn giao dịch/giây (TPS).

Tuy nhiên, tốc độ thanh toán tức thời cũng tạo ra một thách thức nghiêm trọng cho an ninh tài chính: tội phạm lừa đảo trực tuyến và rửa tiền xuyên biên giới có thể tẩu tán hàng trăm triệu đồng qua nhiều ngân hàng và rút sạch tiền mặt tại cây ATM hoặc chuyển đổi sang tài sản mã hóa (USDT P2P) chỉ trong vòng **60–180 giây**.

### 1.2. Bước ngoặt pháp lý Quyết định 2345/QĐ-NHNN và làn sóng lách luật mới
Nhằm ngăn chặn tình trạng sử dụng tài khoản không chính chủ và chiếm đoạt tiền qua mạng, Ngân hàng Nhà nước Việt Nam (NHNN) đã ban hành **Quyết định số 2345/QĐ-NHNN** (có hiệu lực từ 01/07/2024), quy định bắt buộc xác thực sinh trắc học (đối khớp khuôn mặt với dữ liệu CCCD gắn chip tại Cục C06 – Bộ Công an) đối với các giao dịch chuyển tiền đơn lẻ **trên 10.000.000 VND** hoặc tổng giá trị giao dịch **vượt 20.000.000 VND/ngày**.

Dù QĐ 2345 đã làm giảm mạnh các vụ đánh cắp tài khoản trực tiếp, các băng nhóm tội phạm công nghệ cao đã nhanh chóng thích nghi bằng hai chiến thuật tinh vi:
1. **Smurfing (Băm nhỏ tiền né ngưỡng 10 triệu):** Chia nhỏ khoản tiền lừa đảo thành nhiều giao dịch liên tiếp có giá trị từ **8.500.000 – 9.900.000 VND**, chuyển qua mạng lưới **"tài khoản rác" (Mule Accounts)** mới mở, rồi dồn về một tài khoản trùm (Master Aggregator) để rút tiền mặt.
2. **Circular Layering (Rửa tiền phân tầng vòng tròn liên ngân hàng):** Luân chuyển tiền qua chuỗi 4–5 ngân hàng khác nhau ($A \to B \to C \to D \to A$) nhằm làm đứt đoạn khả năng truy vết của hệ thống giám sát nội bộ từng ngân hàng.

### 1.3. Mục tiêu và phạm vi dự án GraphShield
Dự án **GraphShield** xây dựng một nền tảng **Real-time Graph Intelligence & Hybrid ML Middleware** giải quyết triệt để điểm mù của hệ thống phòng chống gian lận truyền thống (SQL RDBMS). Mục tiêu cốt lõi của dự án gồm:
* Mô hình hóa luồng giao dịch thành **Đồ thị có hướng theo thời gian (Temporal Directed Multi-Graph)** trong bộ nhớ với cửa sổ trượt $\Delta t = 300\text{s}$.
* Hiện thực hóa đầy đủ 4 cơ chế thuật toán thực chiến: **Fan-out $\to$ Fan-in Smurfing**, **Tarjan's SCC Directed Cycle ($\mathcal{O}(|V|+|E|)$)**, **Drain Velocity & Merchant Whitelist Guard**, và **Composite Risk Score kết hợp IsolationForest ML**.
* Đảm bảo độ trễ xử lý thực nghiệm **$< 30\text{ ms}$** (đáp ứng dư chuẩn SLA $< 100\text{ ms}$ của Core Banking), tuân thủ tuyệt đối **Nghị định 13/2023/NĐ-CP** (ẩn danh hóa một chiều Salted HMAC-SHA256) và tích hợp cơ chế **Idempotency-Key** chống nạp trùng giao dịch.

---

## 2. PROBLEM STATEMENT (BÀI TOÁN THỰC TẾ TẠI VIỆT NAM)

### 2.1. Vấn đề hiện tại là gì?
1. **Thị trường ngầm tài khoản rác (Mule Account Black Market):** Tội phạm thu mua tài khoản ngân hàng mở mới của sinh viên, lao động tự do hoặc dùng giấy tờ giả với giá 500.000 – 2.000.000 VND/tài khoản. Các tài khoản này có đặc điểm chung: tuổi đời rất ngắn ($< 14$ ngày), chưa xác thực đầy đủ sinh trắc học gắn chip hoặc chỉ hoạt động trong thời gian cực ngắn để trung chuyển dòng tiền bẩn.
2. **Kẽ hở hành vi của Quyết định 2345/QĐ-NHNN:**
   * **Cơ chế né ngưỡng (Threshold Structuring):** Vì ngưỡng xác thực sinh trắc học đơn lẻ là 10.000.000 VND, tội phạm điều hướng các giao dịch về dải `8.500.000 – 9.900.000 VND`.
   * **Thao túng tâm lý (Social Engineering):** Kẻ gian giả danh cơ quan công an, điện lực, thuế hoặc sàn đầu tư để ép nạn nhân *tự quét khuôn mặt của chính mình* trên Mobile Banking. Khi đó, xác thực sinh trắc học 2345 trả về trạng thái "Hợp lệ", nhưng bản chất giao dịch là lừa đảo chiếm đoạt tài sản.
3. **Điểm mù toán học của Cơ sở dữ liệu quan hệ (SQL RDBMS Bottleneck):**
   * Các hệ thống Fraud Detection System (FDS) truyền thống lưu giao dịch trong bảng SQL và dùng các quy tắc rời rạc (`IF amount > 10M`). Nhìn từng dòng riêng lẻ, mỗi lệnh chuyển 9.5 triệu trông hoàn toàn bình thường.
   * Để truy vết luồng tiền đi qua $k$ tầng tài khoản trung gian (ví dụ $k = 5$ bước chuyển liên ngân hàng), SQL phải thực hiện $k-1$ phép `SELF-JOIN` có độ phức tạp tăng theo hàm mũ $\mathcal{O}(|E| \cdot \bar{d}^{k-1})$. Trên cơ sở dữ liệu hàng trăm triệu bản ghi, truy vấn 5-hop kéo dài từ hàng trăm mili-giây đến hàng chục phút $\rightarrow$ **Khi báo động nổ ra thì tiền đã bị rút sạch tại cây ATM**.

### 2.2. Đối tượng nào đang chịu tác động trực tiếp?
| Nhóm đối tượng | Nỗi đau & Thiệt hại thực tế |
| :--- | :--- |
| **Người dân & Khách hàng bán lẻ** | Mất trắng tiền tiết kiệm tích cóp cả đời chỉ sau 2–5 phút bị thao túng tâm lý; khả năng thu hồi tài sản gần như bằng 0 khi tiền đã rút khỏi hệ thống ngân hàng. |
| **Ngân hàng thương mại (VCB, TCB, MB, VPB...)** | Đối mặt áp lực tuân thủ nghiêm ngặt từ NHNN và Bộ Công an; tốn hàng nghìn giờ nhân công đội ngũ FDS/Compliance rà soát Excel thủ công; nguy cơ **chặn nhầm (False Positive)** gây ảnh hưởng trải nghiệm các cửa hàng bán lẻ hợp lệ. |
| **Tổ chức chuyển mạch (NAPAS) & Cơ quan quản lý** | Thiếu cơ chế cảnh báo sớm mạng lưới tài khoản rác xuyên ngân hàng trong thời gian thực mà vẫn bảo vệ bí mật dữ liệu cá nhân theo Nghị định 13/2023/NĐ-CP. |

### 2.3. Tại sao bài toán này cần được giải quyết ngay lập tức?
* **Tính cấp thiết về thời gian:** Khoảng "thời gian vàng" để chặn tẩu tán tiền lừa đảo chỉ kéo dài **60 đến 180 giây** kể từ khi nạn nhân bấm xác nhận chuyển khoản. Mọi giải pháp kiểm toán hậu kiểm (batch processing cuối ngày) đều vô nghĩa đối với việc bảo toàn tài sản nạn nhân.
* **Áp lực pháp lý 2024–2026:** Việc đồng thời phải tuân thủ **QĐ 2345/QĐ-NHNN**, **Luật Phòng chống rửa tiền số 14/2022/QH15** và **Nghị định 13/2023/NĐ-CP** đòi hỏi một kiến trúc kỹ thuật vừa siêu tốc ($< 30\text{ms}$), vừa hiểu cấu trúc mạng lưới (Graph), vừa bảo toàn quyền riêng tư dữ liệu (Pseudonymization).

---

## 3. PROPOSED FINTECH SOLUTION (GIẢI PHÁP FINTECH ĐỀ XUẤT – GRAPHIELD)

### 3.1. Ý tưởng cốt lõi & Các chức năng chính
**GraphShield** là một lớp **Middleware An ninh Tài chính (Core Banking Security Middleware)** vận hành song song với sổ cái hạch toán, chuyển đổi tư duy phát hiện gian lận từ *cấp độ giao dịch rời rạc (Transaction-level)* sang *cấp độ tô-pô mạng lưới theo thời gian (Temporal Graph Topology)*.

**6 nhóm chức năng cốt lõi của hệ thống:**
1. **Tiếp nhận bất đồng bộ & Chống trùng lặp (`Idempotency-Key`):** Nạp bản tin giao dịch VietQR / NAPAS 24/7 vào đồ thị bộ nhớ mà không làm chậm tốc độ hạch toán Core Banking, tự động chặn các bản tin retry trùng lặp do nghẽn mạng.
2. **Ẩn danh hóa một chiều chuẩn Nghị định 13 (`Privacy Vault`):** Băm mã hóa số tài khoản bằng thuật toán Salted HMAC-SHA256 (`hash_8f92a1...`) và che giấu tên chủ tài khoản trên giao diện phân tích SOC; chỉ giải mã khi có lệnh phê duyệt của Cán bộ Tuân thủ (AML Officer) kèm Audit Log bất biến.
3. **Phát hiện mạng lưới Smurfing & Tài khoản rác (`Fan-out -> Fan-in`):** Tự động khoanh vùng chuỗi tài khoản nhận tiền chia nhỏ dưới 10 triệu đồng và gom về trùm rút ATM.
4. **Phát hiện rửa tiền phân tầng vòng tròn (`Tarjan's SCC Cycle`):** Nhận diện các chu trình khép kín liên ngân hàng trong thời gian tuyến tính $\mathcal{O}(|V| + |E|)$.
5. **Miễn trừ cửa hàng hợp lệ (`Merchant Whitelist Guard`):** Phân biệt rạch ròi giữa chuỗi bán lẻ đông khách (Highlands Coffee, WinMart+) với tài khoản rác nhờ động học dòng tiền (Drain Rate $\approx 0\%$) và hồ sơ eKYC Doanh nghiệp (MST).
6. **Can thiệp & Phong tỏa khẩn cấp (`Active Auto-Intervention`):** Phát đồng thời lệnh khóa chiều ghi nợ Core Banking, chặn rút tiền mặt ATM/POS và phát bản tin băm sang liên minh NAPAS 24/7.

### 3.2. Đối tượng người dùng & Quy trình vận hành
* **Chuyên viên vận hành an ninh (SOC / FDS Analyst):** Giám sát đồ thị luồng tiền trực quan ở chế độ ẩn danh NĐ13, phân tích chi tiết 4 thành phần điểm rủi ro của từng Node và kích hoạt phong tỏa khẩn cấp.
* **Cán bộ tuân thủ phòng chống rửa tiền (AML Compliance Officer):** Có quyền giải mã danh tính gốc từ Privacy Vault (có lưu dấu vết kiểm toán) để lập báo cáo giao dịch đáng ngờ (STR) gửi Cục Phòng chống rửa tiền – NHNN.
* **Hệ thống Core Banking / API Gateway:** Tự động gửi sự kiện giao dịch qua REST API và thực thi phản hồi quyết định (`ALLOW`, `CHALLENGE_BIOMETRIC`, `PROTECTIVE_HOLD`, `BLOCK_AND_FREEZE`).

### 3.3. Chi tiết 5 cơ chế toán học & thuật toán cốt lõi

#### Cơ chế 1: Nhận diện phân tán – hội tụ dòng tiền (Fan-out $\to$ Fan-in Smurfing Detection)
Cho đồ thị luồng tiền động $G_t = (V, E_t)$ trong cửa sổ trượt thời gian $T_{\text{window}} = 300\text{ giây}$:
* **Pha 1 (Fan-out – Chia nhỏ tiền né QĐ 2345):** Từ một nút nguồn $S \in V$, tìm tập cạnh có giá trị sát ngưỡng sinh trắc học 10 triệu:
  $$E_{\text{struct}}(S) = \{ (S, M_i) \in E_t \mid W(S, M_i) \in [7.000.000,\ 9.999.999\text{ VND}],\ M_i \notin \mathcal{W}_{\text{Merchant}} \}$$
  Nếu $|E_{\text{struct}}(S)| \ge 3$ đổ về các tài khoản mới lập ($Age(M_i) < 15\text{ ngày}$) hoặc chưa định danh gắn chip $\rightarrow$ kích hoạt cờ cảnh báo **Pre-Aggregation Smurfing**.
* **Pha 2 (Fan-in – Gom tiền về trùm ATM):** Duyệt 2 bước (2-hop) kiểm tra xem $\ge 3$ nút trung gian $M_i$ có đồng loạt chuyển tiền về cùng một nút đích $T$ (Master Aggregator) trong khoảng thời gian trễ $0 \le t_{\text{out}} - t_{\text{in}} \le 300\text{s}$ với **Định luật bảo toàn dòng tiền**:
  $$0.80 \le \frac{\sum_{i=1}^k W(M_i, T)}{\sum_{i=1}^k W(S, M_i)} \le 1.05$$
  Khi thỏa mãn đồng thời điều kiện thời gian và bảo toàn giá trị, toàn bộ chùm $\{M_1, \dots, M_k, T\}$ bị gán $S_{\text{Pattern}} = 100$ (mạng lưới rửa tiền), trong khi nút nguồn $S$ được phân loại đặc biệt là `PROTECTIVE_HOLD` (bảo vệ nạn nhân bị thao túng thay vì khóa oan như tội phạm).

#### Cơ chế 2: Phát hiện chu trình rửa tiền phân tầng (Tarjan's SCC & Directed Cycle Detection)
* Thuật toán **Tarjan's Depth-First Search** phân tách đồ thị $G_t$ thành các Thành phần liên thông mạnh (Strongly Connected Components – SCC) bằng hai mảng chỉ số `indices[v]` (thứ tự thăm) và `lowlink[v]` (chỉ số tổ tiên nhỏ nhất có thể vươn tới) với độ phức tạp tuyến tính tối ưu:
  $$\mathcal{O}(|V| + |E|)$$
* Bên trong mỗi SCC không tầm thường ($|SCC| \ge 3$), thuật toán trích xuất các chu trình có hướng sơ cấp $v_0 \to v_1 \to \dots \to v_{k-1} \to v_0$ và kiểm tra **tỷ lệ bảo toàn giá trị vòng lặp**:
  $$R_{\text{cycle}} = \frac{\min_{e \in C} W(e)}{\max_{e \in C} W(e)} \ge 0.80$$
  (phản ánh mức phí rửa tiền/chuyển đổi sàn OTC thông thường chỉ từ $1\% - 5\%$).

#### Cơ chế 3: Phân tích động học dòng tiền & Hàng rào bảo vệ Merchant (Drain Velocity & Holding Time)
* **Thời gian lưu giữ tối thiểu (Minimum Holding Time – $H_t$):** Tính bằng tìm kiếm nhị phân (`bisect_left`) trên tập mốc thời gian chuyển ra đã sắp xếp với độ phức tạp $\mathcal{O}(d_{\text{in}} \log d_{\text{out}})$:
  $$H_t(u) = \min \{ t_{\text{out}} - t_{\text{in}} \mid t_{\text{out}} \ge t_{\text{in}} \}$$
* **Tỷ lệ xả tiền (Drain Rate – $D_r$):**
  $$D_r(u) = \frac{\sum W_{\text{out}}(u)}{\sum W_{\text{in}}(u)}$$
* Tài khoản rác (Transient Mule) có đặc trưng $D_r \ge 90\%$ và $H_t \le 180\text{s}$ (tiền vào là tẩu tán lập tức). Ngược lại, các chuỗi bán lẻ hợp lệ (Merchant Whitelist có eKYC `ENTERPRISE`, mã số thuế, thâm niên $\ge 180$ ngày) dù nhận hàng chục giao dịch VietQR liên tiếp vẫn có $D_r \approx 0\%$ và được bảo vệ tuyệt đối khỏi chặn nhầm (`0% False Positive`).

#### Cơ chế 4: Hàm chấm điểm rủi ro đồ thị tổng hợp kết hợp Hybrid ML (IsolationForest)
Mỗi nút $u \in V$ được đánh giá qua tổ hợp tuyến tính minh bạch (Explainable Score) kèm xác suất dị biệt từ mô hình học máy không giám sát **IsolationForest**:
$$\text{RiskScore}(u) = \text{clip}_{[1, 99]}\Big(0.40 \cdot S_{\text{Pattern}}(u) + 0.25 \cdot S_{\text{KYC}}(u) + 0.20 \cdot S_{\text{Velocity}}(u) + 0.15 \cdot S_{\text{Centrality}}(u)\Big)$$

Mô hình **IsolationForest** (80 cây cô lập, huấn luyện trên 460 hồ sơ chuẩn gồm 400 tài khoản cá nhân P2P và 60 hồ sơ chuỗi bán lẻ doanh nghiệp) nhận đầu vào 7 đặc trưng tô-pô thời gian: `[in_deg, out_deg, drain_rate, 1/(1+Ht/60), near_2345_ratio, young_account_flag, bank_diversity]`, xuất ra xác suất bất thường `ml_anomaly_prob` $\in [0.01, 0.99]$ hỗ trợ hiệu chỉnh điểm rủi ro và cung cấp tín hiệu cảnh báo sớm cho chuyên viên SOC.

**Ma trận ra quyết định (Decision Matrix):**
| Khoảng Risk Score | Quyết định hệ thống | Hành động nghiệp vụ tương ứng |
| :---: | :--- | :--- |
| `< 50` hoặc Merchant Whitelist | `ALLOW` | Cho phép hạch toán tức thì, lưu vết kiểm toán định kỳ. |
| `50 – 74` | `CHALLENGE_BIOMETRIC` | Kích hoạt xác thực khuôn mặt CCCD gắn chip / VNeID mức 2 + cảnh báo ma sát chống thao túng tâm lý. |
| Nạn nhân Fan-out (`VICTIM`) | `PROTECTIVE_HOLD` | Tạm dừng chiều chuyển ra của nạn nhân và gọi xác nhận bảo vệ số dư còn lại. |
| `>= 75` | `BLOCK_AND_FREEZE` | Chặn giao dịch tức thì, phong tỏa toàn bộ mạng lưới tài khoản rác & trùm gom tiền. |

#### Cơ chế 5: Giao thức Can thiệp & Phong tỏa tự động (Active Auto-Intervention Protocol)
Khi kích hoạt phong tỏa (`POST /api/freeze`), hệ thống phát đồng thời 3 bản tin hành động có mã định danh điện mật (`NAPAS-FRZ-XXXXXXXX`):
1. `CORE_BANKING_DEBIT_FREEZE`: Khóa chiều ghi nợ toàn bộ tài khoản mule trong nội bộ ngân hàng.
2. `ATM_POS_CASHOUT_BLOCK`: Gửi lệnh từ chối rút tiền mặt tại cổng chuyển mạch thẻ ATM/POS.
3. `NAPAS_247_INTERBANK_HASH_BROADCAST`: Phát tán mã băm SHA-256 của tài khoản thụ hưởng sang liên minh NAPAS 24/7 để các ngân hàng thành viên đồng loạt cô lập.

---

## 4. RELATED TECHNOLOGIES (CÔNG NGHỆ LIÊN QUAN & CƠ CHẾ GIẢI QUYẾT BÀI TOÁN TÀI CHÍNH)

| Thành phần công nghệ | Công nghệ cụ thể | Giải quyết vấn đề tài chính như thế nào? |
| :--- | :--- | :--- |
| **In-Memory Temporal Graph** | Python Adjacency Multi-Graph + Sliding Window (`300s`) | Thay thế hoàn toàn phép `JOIN` đệ quy nặng nề của SQL RDBMS; giữ dung lượng RAM ổn định nhờ loại bỏ các giao dịch cũ ngoài cửa sổ trượt, đạt độ trễ **12.22 ms** cho truy vấn 5-hop. |
| **Graph Traversal Algorithms** | Tarjan SCC DFS + 2-Hop Fan-out/Fan-in + Binary Search `bisect` | Phát hiện tức thời các mẫu rửa tiền đa tầng (Smurfing và Circular Layering) với độ phức tạp tuyến tính $\mathcal{O}(|V| + |E|)$, ngăn tẩu tán tiền trước mốc 120 giây rút ATM. |
| **Unsupervised Machine Learning** | `scikit-learn` IsolationForest (80 trees, 7 topological features) | Cung cấp lớp phân tích bất thường đa biến bổ trợ cho bộ luật đồ thị, giúp phát hiện các tài khoản có hành vi lệch chuẩn ngay cả khi kẻ gian thay đổi ngưỡng tiền. |
| **Open Banking API & Resilience** | Flask RESTful API + `Idempotency-Key` TTL Cache + FAPI/mTLS | Chuẩn hóa giao tiếp tích hợp giữa Mobile Banking, API Gateway và GraphShield; cơ chế `Idempotency-Key` ngăn chặn lỗi mạng retry làm tính trùng giao dịch hoặc thổi phồng điểm rủi ro giả. |
| **Privacy-Enhancing Tech (PET)** | Salted HMAC-SHA256 Pseudonymization + Role-Based Privacy Vault | Giải quyết xung đột giữa *giám sát chặt chẽ AML* và *bảo vệ dữ liệu cá nhân theo Nghị định 13/2023/NĐ-CP*: nhân viên SOC phân tích đồ thị trên các mã băm `hash_xxx` mà không thấy thông tin đời tư khách hàng. |
| **SOC Interactive Visualization** | HTML5, Tailwind CSS, Vis.js Network (Static Coordinate Layout) | Trực quan hóa mạng lưới tài khoản rác cố định 100% không rung lắc, hỗ trợ tiêm giao dịch VietQR trực tiếp và phân rã trực quan 4 trọng số điểm rủi ro. |

---

## 5. SYSTEM DESIGN (THIẾT KẾ HỆ THỐNG TOÀN DIỆN)

### 5.1. Kiến trúc tổng thể 4 tầng (System Architecture)
Hệ thống được thiết kế theo mô hình **Asynchronous Event-Driven Middleware** nhằm đảm bảo nguyên tắc *Zero Core Banking Latency Impact*:

![Kiến trúc hệ thống 4 tầng GraphShield](docs/diagrams/system_architecture.png)

```mermaid
flowchart TB
    subgraph L1["Tầng 1: Ingestion Gateway"]
        MB["Mobile Banking / VietQR Client"] --> GW["API Gateway (FAPI / mTLS / Idempotency-Key)"]
        GW -->|"Sync Ledger"| CB["Core Banking Immutable Ledger"]
    end
    subgraph L2["Tầng 2: Privacy & Event Stream"]
        GW -->|"Async Event"| PV["Privacy Vault (Salted HMAC-SHA256 - NĐ 13)"]
        PV -->|"Hashed Edge"| SW["Sliding Window Graph Buffer (Δt = 300s)"]
    end
    subgraph L3["Tầng 3: GraphShield Engine (< 30ms)"]
        SW --> M1["Smurfing Fan-out/Fan-in"]
        SW --> M2["Tarjan SCC Cycle O(V+E)"]
        SW --> M3["Drain Velocity & Whitelist"]
        M1 & M2 & M3 --> M4["Composite Risk + IsolationForest ML"]
    end
    subgraph L4["Tầng 4: Active Intervention & SOC"]
        M4 -->|"Risk >= 75"| FRZ["Auto-Freeze API & ATM Block"]
        M4 -->|"Interbank Alert"| NAPAS["NAPAS 24/7 Hash Broadcast"]
        M4 -->|"Live Telemetry"| SOC["SOC Web Dashboard & Audit Trail"]
    end
```

### 5.2. Sơ đồ Ca sử dụng (Use Case Diagram)

```mermaid
flowchart LR
    CUST(["Khách hàng / Mobile Banking"])
    GW(["Core Banking API Gateway"])
    SOC(["Chuyên viên FDS / SOC Analyst"])
    AML(["Cán bộ Tuân thủ AML Officer"])
    NAPAS(["Hệ thống NAPAS 24/7"])

    subgraph GS["Hệ thống GraphShield AML Middleware"]
        UC1(("UC1: Khởi tạo chuyển tiền VietQR"))
        UC2(("UC2: Nạp giao dịch & Chống trùng lặp"))
        UC3(("UC3: Quét đồ thị Smurfing / Tarjan"))
        UC4(("UC4: Giám sát SOC & Phân rã Risk"))
        UC5(("UC5: Bật/Tắt Ẩn danh NĐ 13"))
        UC6(("UC6: Kích hoạt Phong tỏa khẩn cấp"))
        UC7(("UC7: Giải mã Privacy Vault có Audit"))
        UC8(("UC8: Tiếp nhận bản tin chặn liên NH"))
    end

    CUST --> UC1
    GW --> UC2
    UC2 --> UC3
    SOC --> UC4
    SOC --> UC5
    SOC --> UC6
    AML --> UC7
    UC6 --> UC8
    UC8 --> NAPAS
```

### 5.3. Quy trình nghiệp vụ & Ma trận ra quyết định (Business Process Flow)

![Quy trình nghiệp vụ và Ma trận ra quyết định GraphShield](docs/diagrams/business_process_flow.png)

```mermaid
sequenceDiagram
    autonumber
    participant Client as Mobile Banking / VietQR
    participant GW as API Gateway (Idempotency)
    participant Vault as Privacy Vault (NĐ 13)
    participant Engine as GraphShield Engine
    participant Core as Core Banking / NAPAS

    Client->>GW: Gửi lệnh chuyển 9.600.000đ + Idempotency-Key
    GW->>GW: Kiểm tra Key chống gửi trùng (TTL 600s)
    GW->>Vault: Băm STK bằng Salted HMAC-SHA256
    Vault->>Engine: Đẩy cạnh (hash_src -> hash_dst, 9.6M, t)
    Engine->>Engine: Quét Fan-out/Fan-in + Tarjan SCC + Drain Velocity + IsoForest
    alt Risk Score < 50 hoặc Merchant Whitelist
        Engine-->>Core: ALLOW (Hạch toán bình thường)
    else 50 <= Risk Score < 75 hoặc Victim Fan-out
        Engine-->>Client: CHALLENGE_BIOMETRIC / PROTECTIVE_HOLD (Yêu cầu CCCD Chip QĐ 2345)
    else Risk Score >= 75 (Mule Ring / Master ATM / Cycle)
        Engine->>Core: BLOCK_AND_FREEZE + NAPAS 24/7 Broadcast
        Engine-->>GW: Trả biên bản điện mật NAPAS-FRZ-XXXXXXXX
    end
```

### 5.4. Sơ đồ Luồng dữ liệu (Data Flow Diagram – DFD Level 1)

```mermaid
flowchart LR
    E1["Mobile Banking / NAPAS Stream"] -->|"Raw TX JSON + Idempotency-Key"| P1["1.0 Ingestion & Deduplication"]
    P1 -->|"Check Key"| D1[("D1: Idempotency Cache")]
    P1 -->|"Validated TX"| P2["2.0 NĐ13 Pseudonymization"]
    P2 <-->|"Raw <-> Hash Mapping"| D2[("D2: Encrypted KYC Vault")]
    P2 -->|"Hashed Edge"| P3["3.0 Temporal Graph Update"]
    P3 <-->|"Sliding Window V, E"| D3[("D3: In-Memory Graph Store")]
    P3 -->|"Active Subgraph"| P4["4.0 Multi-Pattern & ML Risk Scoring"]
    P4 -->|"RiskBreakdown & Alerts"| P5["5.0 Intervention & Audit Dispatcher"]
    P5 -->|"Immutable Logs"| D4[("D4: Compliance Audit Ledger")]
    P5 -->|"Freeze / Block Webhook"| E2["Core Banking & NAPAS 24/7"]
```

### 5.5. Thiết kế Cơ sở dữ liệu & Lược đồ Đồ thị (Hybrid Graph + Relational Schema)

Hệ thống kết hợp **In-Memory Property Graph** (tối ưu truy vấn đa tầng tốc độ mili-giây) với **Relational Compliance Store** (lưu vết kiểm toán dài hạn và ánh xạ Privacy Vault):

```mermaid
erDiagram
    ACCOUNT_NODE ||--o{ TRANSACTION_EDGE : "initiates (OUT)"
    ACCOUNT_NODE ||--o{ TRANSACTION_EDGE : "receives (IN)"
    ACCOUNT_NODE ||--|| PRIVACY_VAULT_MAP : "pseudonymized_by"
    ACCOUNT_NODE ||--o{ AUDIT_LOG : "referenced_in"

    ACCOUNT_NODE {
        string account_id PK
        string pseudonym_id UK
        string bank_code
        string kyc_status
        int account_age_days
        float balance
        boolean is_whitelisted_merchant
        string status
    }
    TRANSACTION_EDGE {
        string tx_id PK
        string source_id FK
        string target_id FK
        float amount_vnd
        float timestamp
        string channel
        string idempotency_key UK
    }
    PRIVACY_VAULT_MAP {
        string pseudonym_id PK
        string encrypted_raw_account
        string encrypted_owner_name
        string tax_id
        string salt_version
    }
    AUDIT_LOG {
        string log_id PK
        string event_type
        string actor_role
        string target_hash
        string legal_basis
        datetime created_at
    }
```

### 5.6. Thiết kế Giao diện Người dùng / Wireframe (SOC Dashboard Architecture)
Giao diện trung tâm điều hành an ninh (`templates/index.html` & `index.html`) được chia làm 3 vùng chức năng tĩnh, loại bỏ hoàn toàn rung lắc vật lý (`physics.enabled = false`) để tối ưu khả năng thuyết trình và theo dõi thực chiến:
* **Thanh điều hướng & Chỉ số thời gian thực (Top Bar):** Hiển thị chế độ động cơ (`LIVE PYTHON ENGINE` / `STANDALONE ENGINE`), độ trễ đo thực (`Latency ms`), kích thước đồ thị (`V / E`), tổng tài sản bảo toàn (VNĐ) và công tắc **Ẩn danh Nghị định 13 (`ON/OFF`)**.
* **Thanh kịch bản & Tác vụ (Control Bar):** 4 nút chuyển nhanh kịch bản kiểm chứng + nút **Giả lập GD VietQR** (mở modal tiêm giao dịch kèm `Idempotency-Key`) + nút **Benchmark SQL vs Graph** + nút **KHÓA KHẨN CẤP MULE**.
* **Không gian làm việc 2 cột (Split Workspace):**
  * *Bên trái (70%):* Vùng vẽ đồ thị tương tác Vis.js với tọa độ cố định trực quan, hộp mô tả kịch bản và bảng chú thích 7 loại nút.
  * *Bên phải (30%):* Bảng điều khiển SOC 3 tab: **(1) Cảnh báo vi phạm**, **(2) Chi tiết Node & 4 thanh phân rã trọng số Risk + ML IsoForest + nút Giải mã Vault NĐ13**, và **(3) Nhật ký Audit bất biến**.

---

## 6. IMPLEMENTATION & PROTOTYPE (HIỆN THỰC HÓA, API & 4 KỊCH BẢN DEMO)

### 6.1. Cấu trúc mã nguồn mô-đun hóa đạt chuẩn Production (v4.0)
Mã nguồn được tổ chức theo kiến trúc phân lớp công nghiệp (Clean Production Architecture) với ứng dụng Flask Factory (`create_app`), cấu hình 12-Factor (`.env.example`, `graphshield/config.py`) và đầy đủ hạ tầng đóng gói vận hành:
* `graphshield/models.py` & `graphshield/schemas.py`: Định nghĩa mô hình miền và xác thực chặt dữ liệu vào bằng **Pydantic v2** trả mã lỗi chuẩn **RFC 7807 Problem Details**.
* `graphshield/storage.py` & `graphshield/privacy.py`: Hiện thực lưu trữ bền vững **SQLite WAL**, **Privacy Vault mã hóa tĩnh AES-256-GCM** (PBKDF2-HMAC-SHA256 + AAD chống tráo bản ghi), **Chuỗi kiểm toán chống giả mạo SHA-256 Hash Chain** (`verify_audit_chain()`) và `IdempotencyStore` bền vững qua khởi động lại.
* `graphshield/security.py` & `graphshield/resilience.py`: Hiện thực xác thực **HS256 JWT & `X-API-Key` RBAC** 4 vai trò (`CORE_GATEWAY`, `SOC_ANALYST`, `AML_COMPLIANCE_OFFICER`, `NHNN_AUDITOR`), **Rate Limiter (`HTTP 429`)**, **Core Banking SLA Circuit Breaker**, **Prometheus MetricsRegistry** và ký số HMAC-SHA256 điện mật NAPAS.
* `graphshield/engine.py`: Động cơ `TemporalTransactionGraph` an toàn đa luồng (`threading.RLock`), **Tarjan SCC dạng lặp không đệ quy** (xử lý chu trình sâu 2.500+ nút không tràn ngăn xếp), cơ chế **Bounded-Memory Compaction** chống tràn RAM, Drain Velocity (`bisect_left`), và Hybrid `IsolationForest`.
* `app.py`, `wsgi.py`, `graphshield/openapi.py`: Máy chủ WSGI đa luồng phục vụ `/api/v1/*`, `/healthz`, `/readyz`, `/metrics`, **Swagger OpenAPI 3.1 (`/api/docs`)** và xuất **Hồ sơ STR (`/api/v1/compliance/str-report`)**.
* `Dockerfile`, `docker-compose.yml`, `deploy/prometheus.yml`, `.github/workflows/ci.yml`: Đóng gói Container Gunicorn non-root, cụm giám sát Prometheus và quy trình CI/CD tự động trên GitHub Actions.
* `tests/test_graphshield.py` & `tests/test_production_hardening.py`: Bộ **36 kiểm thử tự động (`pytest`)** bao phủ toàn bộ thuật toán đồ thị, giải mã AES-256-GCM, phát hiện giả mạo chuỗi Audit SHA-256, stress test 16 luồng, khôi phục sau sự cố WAL, RBAC 401/403/200, Rate Limit 429 và Circuit Breaker (**36/36 passed**).

### 6.2. Đặc tả RESTful API (Open Banking Security Endpoints)
| Method | Endpoint | Chức năng chính | Đầu vào / Cơ chế bảo mật |
| :---: | :--- | :--- | :--- |
| `GET` | `/api/health` | Kiểm tra trạng thái sống của động cơ & tuân thủ | Trả số Node/Edge, latency gần nhất, số lần chặn trùng lặp |
| `GET` | `/api/scenario/<name>` | Nạp và chạy lại 1 trong 4 kịch bản qua engine thật | Query `?masked=true\|false` (Bật/tắt ẩn danh NĐ 13) |
| `GET` | `/api/graph` | Lấy trạng thái đồ thị hiện tại không làm mất dữ liệu tiêm | Query `?masked=true\|false` |
| `POST` | `/api/transactions` | Tiêm giao dịch VietQR / NAPAS mới & quét thời gian thực | Header `Idempotency-Key`, JSON `{source_id, target_id, amount, ...}` |
| `POST` | `/api/freeze` | Phong tỏa đơn lẻ hoặc khóa toàn bộ chùm tài khoản mule | `{mode: "auto_ring"\|"single", account_id}` -> Điện mật `NAPAS-FRZ-*` |
| `POST` | `/api/privacy/reveal` | Giải mã danh tính gốc từ Privacy Vault cho Cán bộ AML | Kiểm tra `officer_role` + ghi nhận Audit Log bất biến |
| `GET` | `/api/benchmark` | Trả kết quả thực nghiệm SQL RDBMS vs GraphShield | Đọc trực tiếp từ `benchmarks/benchmark_results.json` |

### 6.3. Kết quả vận hành 4 kịch bản thử nghiệm
1. **Kịch bản 1 – VietQR Thường Ngày (`normal`):** 5 tài khoản đã xác thực CCCD gắn chip thực hiện 4 giao dịch ăn uống/siêu thị (65k – 500k VND). Kết quả: Risk Score `5 – 14/100`, quyết định `ALLOW`, độ trễ `< 9 ms`.
2. **Kịch bản 2 – Smurfing né QĐ 2345 (`smurfing`):** Nạn nhân `VICTIM_HOA` bị thao túng chuyển 4 lệnh `9.2M – 9.8M VND` (tổng 38.1 triệu VND) tới 4 tài khoản rác mới lập 2–5 ngày (`MULE_1..4`), sau đó tiền bị rút dồn về `MASTER_ATM` trong 62–70 giây (Drain Rate `99.5%`). Kết quả: 4 tài khoản mule đạt `94/100`, `MASTER_ATM` đạt `99/100` (`BLOCK_AND_FREEZE`), còn `VICTIM_HOA` được gán `PROTECTIVE_HOLD`. Khi bấm **KHÓA KHẨN CẤP MULE**, 5 tài khoản tội phạm bị đóng băng ngay lập tức, bảo toàn trọn vẹn **38.100.000 VND**.
3. **Kịch bản 3 – Rửa tiền vòng tròn liên ngân hàng (`circular`):** 248 triệu VND xoay vòng qua 4 ngân hàng `VCB -> MB -> TCB -> VPB -> VCB` trong 108 giây với hao hụt chỉ `3.2%`. Thuật toán **Tarjan SCC** phát hiện trọn vẹn chu trình 4 nút, chấm `88 – 99/100` (`BLOCK_AND_FREEZE`).
4. **Kịch bản 4 – Kiểm chứng 0% Chặn nhầm (`merchant_whitelist`):** Chuỗi `Highlands Coffee VN` (đã xác thực `ENTERPRISE`, MST `0309965814`, thâm niên 1.150 ngày) nhận 8 giao dịch VietQR liên tiếp từ 8 ngân hàng khác nhau (bao gồm 1 đơn catering trị giá `9.500.000 VND` sát ngưỡng QĐ 2345). Do `Drain Rate = 0%` và nằm trong danh sách Merchant Whitelist, Risk Score giữ ở mức **`5/100` (`ALLOW`)** — chứng minh khả năng miễn nhiễm với False Positive.

---

## 7. BUSINESS MODEL (MÔ HÌNH KINH DOANH & BUSINESS MODEL CANVAS)

### 7.1. Business Model Canvas (9 Khối Chiến Lược)
| Khối chiến lược | Phân tích cụ thể cho GraphShield tại thị trường Việt Nam |
| :--- | :--- |
| **1. Phân khúc khách hàng (Customer Segments)** | • **Ngân hàng thương mại (Tier 1–3):** VCB, BIDV, VietinBank, TCB, MB, VPBank, ACB, VIB, TPBank.<br>• **Trung gian thanh toán & Ví điện tử:** MoMo, ZaloPay, VNPay, ShopeePay.<br>• **Hạ tầng chuyển mạch quốc gia:** NAPAS (giám sát liên ngân hàng). |
| **2. Tuyên bố giá trị (Value Propositions)** | • Giảm thiểu trên 85% thất thoát do lừa đảo Smurfing né QĐ 2345.<br>• Tăng tốc độ truy vết 5-hop gấp **7.7x** (tại 5.000 GD) và hàng trăm lần ở quy mô triệu giao dịch.<br>• Tự động hóa 90% công việc tra soát thủ công của đội FDS; đảm bảo **0% chặn nhầm** Merchant hợp lệ.<br>• Tuân thủ trọn gói QĐ 2345/QĐ-NHNN & Nghị định 13/2023/NĐ-CP ngay từ kiến trúc lõi. |
| **3. Kênh phân phối (Channels)** | Bán hàng B2B Enterprise trực tiếp tới Khối Quản trị Rủi ro (CRO) & Khối CNTT (CIO/CISO); Đối tác tích hợp hệ thống Core Banking (FPT IS, CMC TS, SVTECH); Cơ chế thử nghiệm có kiểm soát (Fintech Sandbox – NHNN). |
| **4. Quan hệ khách hàng (Customer Relationships)** | Hỗ trợ kỹ thuật 24/7 SLA 99.99%; tùy biến bộ trọng số rủi ro và kịch bản gian lận theo đặc thù từng ngân hàng; đào tạo vận hành đội SOC/AML định kỳ. |
| **5. Dòng doanh thu (Revenue Streams)** | • **Gói B2B SaaS / API Metering:** 80 – 150 VND cho mỗi 1.000 giao dịch phân tích (Tiered Volume Pricing).<br>• **Gói On-Premise / Hybrid Cloud License:** 1,2 – 3,5 tỷ VND/năm/ngân hàng (phù hợp yêu cầu lưu trữ dữ liệu trong nước theo NĐ 53/2022).<br>• **Phí tích hợp & bảo trì (18%/năm):** Tích hợp Core Banking, đào tạo lại mô hình ML theo quý. |
| **6. Nguồn lực chính (Key Resources)** | Đội ngũ kỹ sư Hệ thống phân tán, Đồ thị & AI/ML; Thư viện kịch bản gian lận đặc thù Việt Nam; Chứng chỉ bảo mật PCI-DSS / ISO 27001. |
| **7. Hoạt động chính (Key Activities)** | Nghiên cứu & cập nhật biến thể thủ đoạn lừa đảo mới; Tối ưu hóa hiệu năng bộ nhớ động cơ đồ thị; Kiểm toán tuân thủ pháp lý NHNN. |
| **8. Đối tác chính (Key Partners)** | Công ty CP Thanh toán Quốc gia Việt Nam (**NAPAS**), Trung tâm Thông tin Tín dụng Quốc gia (**CIC**), Cục Cảnh sát QLHC về TTXH (**C06 – Bộ Công an** xác thực CCCD chip), và các nhà cung cấp hạ tầng Cloud nội địa (Viettel Cloud, VNPT Cloud, FPT Cloud). |
| **9. Cơ cấu chi phí (Cost Structure)** | 45% Nhân sự R&D (Graph Engineer, ML, Security); 25% Hạ tầng cụm máy chủ In-Memory High Availability & kiểm thử tải; 15% Tư vấn pháp lý, kiểm định bảo mật PCI-DSS/ISO 27001; 15% Triển khai & kinh doanh B2B. |

### 7.2. Lộ trình triển khai thực tế tại Việt Nam (3 Giai đoạn)
* **Giai đoạn 1 (0–6 tháng – Shadow Mode & NHNN Sandbox):** Tích hợp chạy song song ở chế độ giám sát thụ động (Shadow Mode) tại 1–2 ngân hàng thương mại cổ phần cỡ vừa để tinh chỉnh ngưỡng và đo lường tỷ lệ cảnh báo giả thực tế.
* **Giai đoạn 2 (6–18 tháng – Active Core Intervention):** Kích hoạt chế độ chặn chủ động (Auto-Freeze & Biometric Challenge) cho giao dịch VietQR/NAPAS 24/7; mở rộng sang các ví điện tử lớn.
* **Giai đoạn 3 (18–36 tháng – Liên minh Chia sẻ Rủi ro Liên ngân hàng):** Kết nối trực tiếp lớp cảnh báo mã băm (Pseudonymized Hash Graph) ở tầng chuyển mạch NAPAS để phát hiện các chuỗi rửa tiền vòng tròn đi qua nhiều ngân hàng khác nhau.

---

## 8. SECURITY, RISK AND REGULATION (AN NINH, RỦI RO & KHUNG PHÁP LÝ VIỆT NAM)

### 8.1. Bảo mật dữ liệu & Quyền riêng tư (Data Security & Privacy)
* **Tuân thủ Nghị định 13/2023/NĐ-CP về Bảo vệ dữ liệu cá nhân:** GraphShield áp dụng nguyên tắc *Privacy-by-Design*. Toàn bộ số tài khoản và định danh khách hàng được băm một chiều bằng **Salted HMAC-SHA256** ngay tại biên tiếp nhận (`PrivacyVault`). Chuyên viên SOC chỉ làm việc với token `hash_xxx` và tên đã che ký tự. Việc giải mã ngược chỉ được cấp cho vai trò `AML_COMPLIANCE_OFFICER` / `NHNN_AUDITOR` kèm ghi nhận bất biến vào `Audit Trail`.
* **Chuẩn kết nối tài chính:** Toàn bộ giao tiếp API yêu cầu **TLS 1.3 + Mutual TLS (mTLS)** theo chuẩn **FAPI 1.0 (Financial-grade API)**; dữ liệu lưu trữ tĩnh trong Privacy Vault mã hóa chuẩn **AES-256-GCM** tuân thủ **PCI-DSS v4.0**.
* **Tuân thủ Nghị định 53/2022/NĐ-CP (Luật An ninh mạng):** Toàn bộ dữ liệu giao dịch và bảng ánh xạ danh tính được triển khai On-Premise hoặc trên Private Cloud đặt máy chủ vật lý tại lãnh thổ Việt Nam (Data Localization).

### 8.2. Khung pháp lý phòng chống gian lận & rửa tiền tại Việt Nam
* **Quyết định 2345/QĐ-NHNN:** Tích hợp chặt chẽ các ngưỡng giá trị (10 triệu/lần, 20 triệu/ngày), cờ xác thực `VERIFIED_CHIP` và cơ chế phong tỏa/tạm dừng tài khoản nghi vấn gian lận theo Điều 11.
* **Luật Phòng, chống rửa tiền số 14/2022/QH15 & Thông tư 09/2023/TT-NHNN:** Tự động đóng gói bằng chứng đồ thị (Subgraph Topology, Flow Conservation, Drain Velocity) hỗ trợ ngân hàng lập Báo cáo giao dịch đáng ngờ (STR) gửi Cục Phòng chống rửa tiền trong thời hạn luật định.

### 8.3. Ma trận Quản trị Rủi ro (Công nghệ, Tài chính, Gian lận)
| Nhóm rủi ro | Mô tả rủi ro cụ thể | Biện pháp kiểm soát trong GraphShield |
| :--- | :--- | :--- |
| **Gian lận tài chính (Adversarial Evasion)** | Tội phạm giảm số tiền xuống 6 triệu hoặc kéo dài thời gian "ủ đông" tiền 2–3 ngày trước khi gom. | Kết hợp mô hình học máy không giám sát `IsolationForest`, theo dõi chỉ số *Dormant Suspicious Node* và áp dụng thách thức sinh trắc học VNeID mức 2 khi tài khoản mới bất ngờ xả số dư lớn. |
| **Rủi ro công nghệ (SPOF & Memory OOM)** | Lưu lượng tăng đột biến dịp Tết gây tràn RAM đồ thị hoặc sập middleware làm tắc chuyển tiền khách hàng. | Thiết kế **Bất đồng bộ (Async Event-Driven)** tách khỏi luồng hạch toán chính; áp dụng **Circuit Breaker (Fail-Open cho giao dịch nhỏ)**; giới hạn kích thước RAM bằng **Sliding Time Window** tự động dọn cạnh hết hạn. |
| **Rủi ro lặp bản tin (Network Retry)** | Mạng di động chập chờn khiến ứng dụng gửi trùng 1 giao dịch 3 lần, gây báo động Smurfing giả. | Áp dụng bắt buộc **`Idempotency-Key`** với TTL Cache tại API Gateway (đã kiểm chứng tự động trong `tests/test_graphshield.py`). |
| **Rủi ro tài chính & Chặn nhầm (False Positive)** | Khóa nhầm tài khoản quán ăn, siêu thị, đại lý bán lẻ nhận hàng trăm lượt quét VietQR mỗi giờ gây khiếu nại và tổn hại uy tín. | Áp dụng cơ chế 3 lớp **Merchant Whitelist Guard** (eKYC Doanh nghiệp + MST + thâm niên $\ge 180$ ngày + kiểm tra Drain Rate $\approx 0\%$), đạt **0.0% FPR** trên toàn bộ chuỗi bán lẻ thử nghiệm. |

---

## 9. EVALUATION & DISCUSSION (ĐÁNH GIÁ THỰC NGHIỆM & THẢO LUẬN)

### 9.1. Môi trường & Tập dữ liệu mô phỏng thực nghiệm
Để đánh giá khách quan, chúng tôi xây dựng kịch bản thực nghiệm tái lập hoàn toàn (`benchmarks/benchmark_graph_vs_sql.py`, seed `2345`) trên tập dữ liệu mô phỏng thanh toán liên ngân hàng Việt Nam (`data/simulated_vietqr_napas_5000.csv`):
* **Quy mô dữ liệu:** **5.000 giao dịch** phát sinh trong 1 giờ cao điểm (3.600 giây) qua **725 tài khoản** thuộc 12 ngân hàng Việt Nam (VCB, TCB, MB, VPB, BIDV, ACB, VietinBank, VIB, TPB, MSB, OCB, LPB).
* **Nhãn sự thật (Ground Truth):**
  * **15 mạng lưới Smurfing QĐ 2345** (75 tài khoản gian lận gồm 60 mule + 15 trùm gom ATM; 120 cạnh giao dịch).
  * **10 chuỗi Rửa tiền vòng tròn liên ngân hàng** (40 tài khoản vỏ bọc; 40 cạnh giao dịch).
  * **10 Chuỗi bán lẻ Merchant Whitelist** (Highlands Coffee, WinMart+, Long Châu... nhận 200 giao dịch VietQR tập trung để đo tỷ lệ chặn nhầm).
  * **4.640 giao dịch P2P / thương mại hợp lệ** làm nhiễu nền.

### 9.2. So sánh độ trễ truy vết đa tầng: SQL RDBMS vs GraphShield
Bảng dưới đây trình bày kết quả đo thực tế trên cùng tập 5.000 giao dịch (SQLite RDBMS đã đánh chỉ mục B-Tree trên `(source_id, timestamp)` và `(target_id, timestamp)` so với động cơ `TemporalTransactionGraph`):

| Độ sâu truy vết | SQL RDBMS Self-JOIN (ms) | GraphShield Engine $\mathcal{O}(\|V\|+\|E\|)$ (ms) | Mức tăng tốc (Speedup) | So với SLA Core Banking (100 ms) |
| :---: | :---: | :---: | :---: | :--- |
| **2-Hop** | `3.89 ms` | **`0.83 ms`** | **4.7x** | Cả hai đạt chuẩn |
| **3-Hop** | `17.05 ms` | **`2.99 ms`** | **5.7x** | Cả hai đạt chuẩn |
| **4-Hop** | `49.55 ms` | **`11.97 ms`** | **4.1x** | SQL bắt đầu tăng dốc mạnh |
| **5-Hop** | **`94.64 ms`** | **`12.22 ms`** | **7.7x** | **SQL chạm trần SLA 100ms; GraphShield ổn định ~12ms** |

* **Các thông số vận hành toàn hệ thống đo được:**
  * Thông lượng nạp cạnh (Ingestion Throughput): **`111.914,7 TPS`**.
  * Thông lượng đánh giá streaming toàn luồng: **`9.938,6 TPS`**.
  * Độ trễ đánh giá trung bình mỗi cửa sổ trượt (kèm IsolationForest ML): **`27.95 ms`** (P95 = **`33.14 ms`**) — nằm gọn trong tiêu chuẩn Core Banking ($< 100\text{ms}$).

![So sánh độ trễ truy vết đa tầng SQL RDBMS vs GraphShield](docs/diagrams/latency_graph_vs_sql.png)

> **Phân tích mở rộng quy mô:** Ngay ở quy mô khiêm tốn 5.000 giao dịch, độ trễ truy vấn `SELF-JOIN` của SQL đã tăng gấp **24,3 lần** khi đi từ 2-hop (`3.89 ms`) lên 5-hop (`94.64 ms`) và tiệm cận ngưỡng SLA 100 ms. Ở quy mô thực tế của một ngân hàng thương mại Việt Nam (500.000 – 2.000.000 giao dịch/giờ), độ phức tạp hàm mũ $\mathcal{O}(|E| \cdot \bar{d}^{k-1})$ khiến RDBMS mất hàng chục giây đến hàng phút, trong khi cấu trúc đồ thị danh sách kề kết hợp Tarjan $\mathcal{O}(|V| + |E|)$ của GraphShield giữ tốc độ tăng trưởng tuyến tính ổn định.

### 9.3. Đánh giá độ chính xác & Miễn nhiễm Chặn nhầm (Accuracy & Merchant FPR)

| Nhóm đánh giá | TP | FP | FN | TN | Precision (%) | Recall (%) | F1-Score (%) | FPR (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Smurfing QĐ 2345 (Fan-out $\to$ Fan-in)** | 75 | 0 | 0 | 610 | **100.0%** | **100.0%** | **100.0%** | 0.0% |
| **Rửa tiền vòng tròn (Tarjan SCC Cycle)** | 40 | 0 | 0 | 610 | **100.0%** | **100.0%** | **100.0%** | 0.0% |
| **Tổng hợp toàn hệ thống (725 TK)** | **115** | **0** | **0** | **610** | **100.0%** | **100.0%** | **100.0%** | **0.0%** |
| **Kiểm chứng Chuỗi Bán Lẻ (10 Merchant)** | — | **0** | — | **10** | — | — | — | **0.0% (0/10)** |

![Hiệu quả phát hiện gian lận trên tập dữ liệu mô phỏng](docs/diagrams/detection_accuracy_metrics.png)

### 9.4. Phân tích phân rã điểm rủi ro (Explainability Discussion)
Một ưu điểm lớn của GraphShield so với các mô hình "hộp đen" (Black-box Deep Learning) là **tính giải thích cao (Explainability)** — yếu tố bắt buộc khi giải trình pháp lý trước khách hàng và Thanh tra Ngân hàng Nhà nước:

![Phân rã điểm rủi ro tổng hợp theo từng đối tượng](docs/diagrams/risk_score_decomposition.png)

Biểu đồ trên chứng minh ranh giới tách biệt cực kỳ rõ ràng giữa tài khoản hợp lệ (`5 – 14/100`), nút trung gian rửa tiền vòng tròn (`91/100`), tài khoản rác Smurfing (`94/100`) và trùm gom tiền ATM (`99/100`), giúp đội ngũ SOC tự tin ra quyết định phong tỏa ngay trong tích tắc.

---

## 10. CONCLUSION AND FUTURE WORK (KẾT LUẬN, HẠN CHẾ & HƯỚNG PHÁT TRIỂN)

### 10.1. Kết luận & Kết quả đạt được
Dự án **GraphShield** đã xây dựng trọn vẹn từ nền tảng lý thuyết, kiến trúc hệ thống, bộ thuật toán đồ thị kết hợp Học máy đến giao diện demo tương tác và kiểm chứng thực nghiệm:
1. Giải quyết trúng vấn nạn thời sự nhất của ngành ngân hàng Việt Nam hiện nay: **mạng lưới tài khoản rác và thủ đoạn Smurfing né ngưỡng 10 triệu của Quyết định 2345/QĐ-NHNN**.
2. Hiện thực hóa thành công động cơ đồ thị chuẩn Production (`v4.0`) đạt **100% F1-Score**, **0% False Positive trên Merchant Whitelist**, tốc độ nạp **111.914 TPS**, độ trễ 5-hop **12.22 ms** (nhanh hơn **7.7x** SQL RDBMS), xử lý chu trình sâu 2.500 tầng không tràn stack, an toàn 16 luồng đồng thời, vượt qua **36/36 ca kiểm thử tự động (`pytest`)** và tích hợp CI/CD GitHub Actions + Docker Compose + Prometheus.
3. Tích hợp thực tế các chuẩn mực bảo mật và pháp lý cao nhất: **AES-256-GCM Encrypted Privacy Vault**, **SHA-256 Tamper-Evident Audit Chain**, **HS256 JWT RBAC**, **Pydantic v2 / RFC 7807**, **Rate Limiter & Circuit Breaker**, **OpenAPI 3.1 Swagger Docs**, xuất **Hồ sơ STR** theo Luật PCRT 14/2022/QH15 và biên bản điện mật ký số HMAC-SHA256 **NAPAS 24/7**.

### 10.2. Hạn chế hiện tại của bản thử nghiệm (Prototype Limitations)
* Dữ liệu đánh giá hiện tại là tập dữ liệu mô phỏng chuẩn hóa (5.000 giao dịch) do giới hạn bảo mật không thể tiếp cận dữ liệu giao dịch thực của ngân hàng thương mại.
* Động cơ hiện chạy đơn nút (Single-node In-Memory Python); khi mở rộng lên cấp độ quốc gia hàng chục nghìn TPS liên tục cần chuyển đổi sang kiến trúc đồ thị phân tán (Distributed Graph Partitioning) trên cụm Rust/C++ hoặc Neo4j Cluster + Apache Flink.

### 10.3. Hướng phát triển tương lai (Future Work)
1. **Temporal Graph Neural Networks (TGN / GraphSAGE):** Nâng cấp tầng ML từ IsolationForest sang mạng nơ-ron đồ thị thời gian để học tự động các mẫu lẩn trốn tinh vi mới (ví dụ: chia nhỏ tiền kéo dài qua nhiều ngày hoặc kết hợp mua thẻ cào/tiền số).
2. **Federated Graph Learning liên ngân hàng:** Ứng dụng Học máy liên minh kết hợp Mật mã học (Zero-Knowledge / Secure Multi-Party Computation) giúp các ngân hàng tại Việt Nam cùng truy vết chuỗi rửa tiền xuyên ngân hàng mà không cần chia sẻ dữ liệu giao dịch thô cho nhau.
3. **Tích hợp Phân tích Hành vi Sinh trắc học (Behavioral Biometrics):** Kết nối thêm tín hiệu cảm biến thiết bị di động (tốc độ gõ, rung tay, đang nghe cuộc gọi lạ khi chuyển khoản) để phát hiện sớm nạn nhân bị thao túng tâm lý trước khi lệnh chuyển đầu tiên được gửi đi.

---

## 11. REFERENCES (TÀI LIỆU THAM KHẢO)

1. **Ngân hàng Nhà nước Việt Nam (2023).** *Quyết định số 2345/QĐ-NHNN ngày 18/12/2023 về việc triển khai các giải pháp an toàn, bảo mật trong thanh toán trực tuyến và thanh toán thẻ ngân hàng.*
2. **Quốc hội nước CHXHCN Việt Nam (2022).** *Luật Phòng, chống rửa tiền số 14/2022/QH15* và *Thông tư số 09/2023/TT-NHNN hướng dẫn thực hiện một số điều của Luật Phòng, chống rửa tiền.*
3. **Chính phủ nước CHXHCN Việt Nam (2023).** *Nghị định số 13/2023/NĐ-CP ngày 17/04/2023 về bảo vệ dữ liệu cá nhân.*
4. **Chính phủ nước CHXHCN Việt Nam (2022).** *Nghị định số 53/2022/NĐ-CP quy định chi tiết một số điều của Luật An ninh mạng.*
5. **Tarjan, R. (1972).** *Depth-First Search and Linear Graph Algorithms.* SIAM Journal on Computing, 1(2), 146–160.
6. **Liu, F. T., Ting, K. M., & Zhou, Z. H. (2008).** *Isolation Forest.* Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), pp. 413–422.
7. **Weber, M., Domeniconi, G., Chen, J., Weidele, D. K. I., Bellei, C., Robinson, T., & Leiserson, C. E. (2019).** *Anti-Money Laundering in Bitcoin: Experimenting with Graph Convolutional Networks for Financial Forensics.* KDD Workshop on Anomaly Detection in Finance.
8. **OpenID Foundation (2024).** *Financial-grade API (FAPI) 1.0 Security Profile & Mutual-TLS Client Authentication Specifications.*
9. **NAPAS – National Payment Corporation of Vietnam (2024).** *Chuẩn cơ sở về Mã QR trong thanh toán (VietQR / EMVCo Merchant-Presented Mode) & Hệ thống chuyển mạch NAPAS 24/7.*
