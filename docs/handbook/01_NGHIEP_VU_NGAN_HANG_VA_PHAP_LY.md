# Chương 1: Nghiệp Vụ Ngân Hàng Số, Thủ Đoạn Rửa Tiền & Pháp Lý Việt Nam

> **Mục tiêu Chương 1:** Trước khi chạm vào bất kỳ dòng code Python hay thuật toán nào, bạn cần hiểu **ngân hàng vận hành ra sao**, **tội phạm rửa tiền lách luật kiểu gì**, **tại sao phần mềm ngân hàng cũ không bắt được chúng**, và **những bộ luật nào của Việt Nam bắt buộc hệ thống phải thiết kế đúng như GraphShield v4.0**.

---

## 1.1. Điều Gì Xảy Ra Trong 2 Giây Khi Bạn Quét Mã VietQR?

Mỗi ngày tại Việt Nam có hàng chục triệu giao dịch chuyển tiền nhanh 24/7 qua **VietQR** và mạng lưới chuyển mạch quốc gia **NAPAS 24/7**. Khi bạn mở app Vietcombank quét mã QR trả 65.000 đ mua cà phê tại tài khoản Techcombank, phía sau màn hình diễn ra một chuỗi bước siêu tốc chỉ gói gọn trong **1 đến 2 giây**:

```mermaid
sequenceDiagram
    participant App as App Mobile Banking (VCB)
    participant GW as API Gateway Ngân hàng
    participant GS as GraphShield AML Middleware (< 100 ms)
    participant Core as Core Banking (Sổ cái VCB)
    participant NAPAS as Chuyển mạch NAPAS 24/7
    participant Dest as Ngân hàng nhận (Techcombank)

    App->>GW: 1. Lệnh chuyển tiền (Idempotency-Key + Thông tin GD)
    GW->>GS: 2. Gửi kiểm tra gian lận thời gian thực (POST /api/v1/transactions)
    GS->>GS: 3. Quét Đồ thị + Tính Risk Score (~12 ms)
    GS-->>GW: 4. Trả quyết định: ALLOW / CHALLENGE_BIOMETRIC / BLOCK_AND_FREEZE
    alt Nếu ALLOW
        GW->>Core: 5. Trừ tiền sổ cái nguồn
        Core->>NAPAS: 6. Phát điện chuyển tiền liên ngân hàng
        NAPAS->>Dest: 7. Ghi có ngay lập tức cho người nhận
        Dest-->>App: 8. Báo "Chuyển tiền thành công!" (Tổng ~1.5 giây)
    else Nếu BLOCK_AND_FREEZE
        GW-->>App: 5b. Chặn giao dịch + Phát điện mật NAPAS phong tỏa ổ Mule!
    end
```

### Tại sao ngân hàng ép "Ngân sách Thời gian" SLA < 100 ms cho hệ thống chống gian lận?

Hãy thử tính ngân sách thời gian của 1 giao dịch 1,5 giây (`1.500 ms`):
- Mạng 4G/5G từ điện thoại lên máy chủ ngân hàng (2 chiều): ~`300–500 ms`.
- Kiểm tra chữ ký số, số dư tài khoản, ghi sổ cái Core Banking: ~`200–400 ms`.
- Định tuyến qua NAPAS 24/7 và chờ ngân hàng đích xác nhận ghi có: ~`400–600 ms`.

Phần thời gian còn lại dành cho **hệ thống soi gian lận AML** chỉ là **tối đa 100 mili-giây (`0.1 giây`)**!
- Nếu hệ thống AML chạy mất **2–3 giây**, toàn bộ trải nghiệm quét QR thanh toán ở quán cà phê, siêu thị giờ cao điểm sẽ bị xoay vòng tròn, gây **timeout (hết giờ)** hàng loạt và làm sập cổng thanh toán.
- Vì vậy, trong `graphshield/config.py`, hằng số **`sla_budget_ms = 100.0`** được xem là **lằn ranh sinh tử** của toàn bộ kiến trúc.

> **Ghi nhớ quan trọng:** Một giao dịch chuyển tiền nhanh 24/7 một khi đã chạy qua bước 7 (**Finality — tính không thể đảo ngược**), ngân hàng gửi **không thể tự ý đòi lại tiền** nếu tiền đã bị rút khỏi cây ATM bên ngân hàng nhận. Do đó, hệ thống chống rửa tiền bắt buộc phải chạy **Real-time (thời gian thực, dưới 100 ms)** chứ không thể chờ cuối ngày mới chạy báo cáo (Batch Processing — lúc đó tiền đã biến mất từ lâu!).

---

## 1.2. Ba Giai Đoạn Của Một Vụ Rửa Tiền & Thủ Đoạn Lừa Đảo Tại Việt Nam

Trong nghiệp vụ AML quốc tế (chuẩn FATF) và Luật Phòng, chống rửa tiền Việt Nam, tiền bẩn luôn đi qua **3 giai đoạn kinh điển**:

| Giai đoạn | Tên tiếng Anh | Bản chất nghiệp vụ | Ví dụ thực tế tại Việt Nam |
| :---: | :--- | :--- | :--- |
| **1** | **Placement** *(Sắp đặt / Bơm tiền)* | Đưa tiền bất chính (lừa đảo mạo danh công an, lừa việc nhẹ lương cao, cờ bạc online) vào hệ thống ngân hàng lần đầu tiên. | Chị Hoa (`VICTIM_HOA`, Vietcombank) bị kẻ giả danh "cán bộ điều tra" thao túng tâm lý, buộc chuyển `38,1 triệu VND` vào các tài khoản "tạm giữ xác minh". |
| **2** | **Layering** *(Phân lớp / Tẩy dấu vết)* | Chia nhỏ, chuyển lòng vòng qua nhiều tài khoản trung gian (**Mule Accounts**) ở nhiều ngân hàng khác nhau (`VIB → VPBank → TPBank → MSB → LPBank`) hoặc xoay vòng tròn để cắt đứt dấu vết điều tra. | Tiền từ chị Hoa được băm thành 4 lệnh `9.5tr, 9.8tr, 9.2tr, 9.6tr` đẩy vào 4 tài khoản rác mới mở 2–5 ngày (`MULE_1..4`), hoặc 248 triệu bị xoay vòng `VCB → MB → TCB → VPB → VCB`. |
| **3** | **Integration** *(Hòa nhập / Thu hồi)* | Gom toàn bộ tiền đã tẩy dấu vết về tài khoản đích (`MASTER_ATM`), rút tiền mặt tại ATM, mua vàng hoặc đổi sang tiền mã hóa USDT trên sàn OTC để hợp thức hóa. | Chỉ **62–70 giây** sau khi nhận tiền, cả 4 `MULE` đồng loạt chuyển `37,9 triệu` về `MASTER_ATM` (tài khoản dùng giấy tờ giả tại LPBank) để tay chân rút sạch tại cây ATM. |

> **Cửa sổ vàng 120 giây:** Theo thống kê thực tế từ các vụ án công nghệ cao tại Việt Nam, thời gian từ lúc nạn nhân nhấn "Xác nhận chuyển tiền" đến lúc tiền bị tẩu tán qua 2–3 tầng ngân hàng và rút ra ngoài chỉ kéo dài **60 đến 180 giây**. Nếu ngân hàng không phát hiện và khóa mạng lưới trong cửa sổ này, khả năng thu hồi tài sản cho nạn nhân gần như bằng **0%**.

---

## 1.3. Quyết Định 2345/QĐ-NHNN Và Hai "Lỗ Hổng" Tội Phạm Khai Thác

Từ ngày **01/07/2024**, Ngân hàng Nhà nước Việt Nam áp dụng **Quyết định số 2345/QĐ-NHNN** về triển khai các giải pháp an toàn, bảo mật trong thanh toán trực tuyến và thanh toán thẻ ngân hàng.

### Quy định cốt lõi của QĐ 2345/QĐ-NHNN
- **Ngưỡng giao dịch đơn lẻ:** Chuyển tiền khác chủ tài khoản có giá trị **> 10.000.000 VND / lần** → **Bắt buộc xác thực sinh trắc học khuôn mặt** đối khớp với dữ liệu sinh trắc học lưu trong chip CCCD (cơ sở dữ liệu C06 — Bộ Công an).
- **Ngưỡng tổng trong ngày:** Tổng giá trị các giao dịch chuyển tiền trong ngày vượt **> 20.000.000 VND** → Bắt buộc xác thực sinh trắc học cho các giao dịch tiếp theo.
- **Điều 11 QĐ 2345:** Quy định cơ chế giám sát, nhận diện tài khoản nghi ngờ gian lận và phối hợp cảnh báo/phong tỏa khẩn cấp giữa các tổ chức tín dụng và tổ chức chuyển mạch (NAPAS).

### Tội phạm đã "lách" QĐ 2345 như thế nào?

Quyết định 2345 cực kỳ hiệu quả trong việc chặn tội phạm chiếm quyền điều khiển điện thoại (cài app chứa mã độc chiếm OTP) để vét sạch trăm triệu trong một lệnh. Tuy nhiên, bọn tội phạm lập tức tiến hóa sang **2 lỗ hổng mới**:

1. **Lỗ hổng 1 — Smurfing (Băm nhỏ dưới ngưỡng 10 triệu):**
   - Kẻ gian cài sẵn kịch bản: mọi giao dịch chuyển đi và trung chuyển đều cố tình giữ trong dải **`7.000.000 – 9.999.000 VND`** (nhất là `8.5–9.9 triệu`) để **không kích hoạt sinh trắc học đơn lẻ** ở các tài khoản trung gian (vì chủ tài khoản rác sau khi bán tài khoản đã không còn ngồi cạnh kẻ gian để quét mặt giúp nữa!).
   - Để vượt qua giới hạn `20 triệu/ngày` của một tài khoản rác, chúng mua hàng chục tài khoản rác giá rẻ (`MULE_1`, `MULE_2`, `MULE_3`, `MULE_4`...) và phân tải mỗi tài khoản chỉ gánh **1 lệnh `9.5 triệu`** rồi đẩy ngay về trùm `MASTER_ATM`.
   - Trong `graphshield/engine.py` (dòng 92–94), GraphShield định nghĩa chính xác 3 hằng số pháp lý này:
     ```python
     QD2345_SINGLE_THRESHOLD = 10_000_000.0  # Ngưỡng sinh trắc học đơn lẻ
     QD2345_STRUCTURING_LOW  =  7_000_000.0  # Vùng nghi vấn băm nhỏ (7M <= amount < 10M)
     QD2345_DAILY_THRESHOLD  = 20_000_000.0  # Ngưỡng cộng dồn trong ngày
     ```

2. **Lỗ hổng 2 — Thao túng tâm lý (Social Engineering):**
   - Với chính nạn nhân (`VICTIM_HOA`), kẻ gian không cần đánh cắp mật khẩu — chúng lừa để **chính chị Hoa tự đưa mặt vào quét sinh trắc học thật**! Do đó, dù giao dịch vượt qua lớp xác thực sinh trắc học, bản chất dòng tiền vẫn là bị lừa đảo.
   - **Điểm nhân văn trong thiết kế GraphShield:** Khi bắt được ổ Smurfing, hệ thống **KHÔNG đóng băng hình sự chị Hoa chung với bọn tội phạm**, mà gán trạng thái **`PROTECTIVE_HOLD` (Tạm giữ bảo vệ nạn nhân)** cho `VICTIM_HOA` để ngân hàng gọi điện cảnh báo, còn **`BLOCK_AND_FREEZE`** chỉ giáng xuống 4 `MULE` và `MASTER_ATM`!

---

## 1.4. Tại Sao Hệ Thống SQL RDBMS Truyền Thống Bị "Mù" Và Bùng Nổ Độ Trễ?

Hầu hết ngân hàng truyền thống đang dùng **Hệ quản trị CSDL quan hệ (SQL RDBMS)** như Oracle, PostgreSQL, SQL Server với 1 bảng khổng lồ `transactions(tx_id, source_id, target_id, amount, timestamp)`.

### Điểm mù 1: Rule tĩnh theo từng dòng (Row-level Rules)
Nếu bạn nhìn riêng từng dòng trong bảng dưới đây, bạn có thấy gì bất thường không?

| `tx_id` | `source_id` | `target_id` | `amount_vnd` | `timestamp` | Đánh giá nếu chỉ nhìn 1 dòng |
| :--- | :--- | :--- | ---: | :---: | :--- |
| `TX-S01` | `VICTIM_HOA` | `MULE_1` | 9.500.000 | `t + 10s` | `< 10 triệu` → Hợp lệ! |
| `TX-S02` | `VICTIM_HOA` | `MULE_2` | 9.800.000 | `t + 18s` | `< 10 triệu` → Hợp lệ! |
| `TX-S05` | `MULE_1` | `MASTER_ATM` | 9.450.000 | `t + 72s` | `< 10 triệu` → Hợp lệ! |
| `TX-S06` | `MULE_2` | `MASTER_ATM` | 9.750.000 | `t + 84s` | `< 10 triệu` → Hợp lệ! |

**Từng dòng riêng lẻ đều hoàn toàn "sạch"!** Chỉ khi **nối chúng lại thành mạng lưới (Đồ thị)** bạn mới giật mình thấy cấu trúc hình thoi `VICTIM_HOA → {MULE_1..4} → MASTER_ATM` chuyển nguyên `99.48%` số tiền trong `~65 giây`!

### Điểm mù 2: Thảm họa `SELF-JOIN` đa tầng của SQL
Vậy nếu cố viết câu lệnh SQL để tìm chuỗi rửa tiền 5 tầng (`A → B → C → D → E → F`), SQL phải tự ghép bảng `transactions` với chính nó **5 lần** (`SELF-JOIN`):

```sql
SELECT COUNT(*) FROM transactions t1
JOIN transactions t2 ON t1.target_id = t2.source_id AND t2.timestamp >= t1.timestamp AND t2.timestamp - t1.timestamp <= 3600
JOIN transactions t3 ON t2.target_id = t3.source_id AND t3.timestamp >= t2.timestamp AND t3.timestamp - t2.timestamp <= 3600
JOIN transactions t4 ON t3.target_id = t4.source_id AND t4.timestamp >= t3.timestamp AND t4.timestamp - t3.timestamp <= 3600
JOIN transactions t5 ON t4.target_id = t5.source_id AND t5.timestamp >= t4.timestamp AND t5.timestamp - t4.timestamp <= 3600;
```

**Chuyện gì xảy ra bên trong máy tính?**
- Dù đã đánh chỉ mục B-Tree (`CREATE INDEX idx_tx_src_ts`), mỗi tầng `JOIN` vẫn phải tra cứu hàng loạt nhánh giao dịch trung gian rồi nhân tổ hợp với nhau.
- Độ phức tạp của truy vấn `k` tầng trên bảng có `|E|` dòng và bậc trung bình `d̄` phình to theo **hàm mũ**: `O(|E| · d̄^(k-1))`.
- Trong khi đó, **GraphShield** lưu sẵn danh sách kề (`out_adj[u]`, `in_adj[v]`) trực tiếp bằng con trỏ trong RAM, nên việc duyệt toàn bộ đồ thị hay tìm chu trình sâu bất kỳ (Tarjan's SCC) chỉ tốn **thời gian tuyến tính `O(|V| + |E|)`**!

### Con số thực nghiệm đo thật trong chính repo này (`benchmarks/benchmark_results.json`)
Trên tập dữ liệu **5.000 giao dịch** (`725` tài khoản, 12 ngân hàng Việt Nam), chạy đối chứng trực tiếp trong [`benchmarks/benchmark_graph_vs_sql.py`](../../benchmarks/benchmark_graph_vs_sql.py):

| Độ sâu truy vết | SQLite RDBMS (`SELF-JOIN` có Index) | **GraphShield (`O(\|V\|+\|E\|)`)** | Tốc độ vượt trội | So với SLA 100 ms |
| :---: | :---: | :---: | :---: | :---: |
| **2-Hop** | `3.89 ms` | **`0.83 ms`** | Nhanh hơn **4.7x** | Đạt |
| **3-Hop** | `17.05 ms` | **`2.99 ms`** | Nhanh hơn **5.7x** | Đạt |
| **4-Hop** | `49.55 ms` | **`11.97 ms`** | Nhanh hơn **4.1x** | Đạt |
| **5-Hop** | **`94.64 ms`** *(sát trần vỡ SLA!)* | **`12.22 ms`** | **Nhanh hơn 7.7x** | **GraphShield giữ vững SLA!** |

> **Góc nhìn thực tế:** Mới chỉ 5.000 giao dịch trong 1 giờ mà SQL 5-Hop đã leo lên `94.64 ms`. Ở ngân hàng lớn có 500.000 giao dịch/giờ, SQL `SELF-JOIN` sẽ tốn hàng chục giây và treo máy chủ ngay lập tức — trong khi GraphShield có cơ chế **Cửa sổ trượt 300 giây** + **Danh sách kề RAM** nên vẫn giữ độ trễ chỉ vài chục miligiây!

---

## 1.5. Tứ Trụ Pháp Lý Việt Nam Định Hình Kiến Trúc GraphShield

Không có một dòng tính năng nào trong GraphShield được viết "cho đẹp". Mỗi lớp bảo mật đều sinh ra để đáp ứng **1 điều luật cụ thể của Việt Nam**:

| Văn bản pháp lý | Yêu cầu bắt buộc từ pháp luật | Cách GraphShield v4.0 hiện thực hóa trong code |
| :--- | :--- | :--- |
| **1. Quyết định 2345/QĐ-NHNN** | Giám sát ngưỡng `10 triệu/lần`, `20 triệu/ngày`; phân loại xác thực sinh trắc học gắn chip; phong tỏa khẩn cấp tài khoản nghi vấn (Điều 11). | Phát hiện Smurfing vùng `7M–10M VND`, chấm điểm KYC (`VERIFIED_CHIP` vs `UNVERIFIED`/`FAKE_ID`), phát điện mật NAPAS ký số **HMAC-SHA256** (`freeze_accounts()`). |
| **2. Nghị định 13/2023/NĐ-CP** *(Bảo vệ Dữ liệu Cá nhân)* | Dữ liệu tài chính là **dữ liệu cá nhân nhạy cảm**. Phải ẩn danh/mã hóa khi xử lý, phân quyền tối thiểu (*Least Privilege*), ghi nhật ký mọi lượt truy cập thông tin thật. | **Salted HMAC-SHA256** ẩn danh trên màn hình SOC (`hash_xxxxxxxxxxxx`), mã hóa tĩnh **AES-256-GCM + AAD** trong `vault_records`, chỉ `AML_COMPLIANCE_OFFICER` / `NHNN_AUDITOR` mới được giải mã (`POST /api/v1/privacy/reveal`), ghi **SHA-256 Audit Chain** chống chối bỏ. |
| **3. Luật Phòng, chống rửa tiền 14/2022/QH15 & Thông tư 09/2023/TT-NHNN** | Tổ chức báo cáo phải lưu giữ hồ sơ ít nhất 5 năm, phát hiện giao dịch phức tạp bất thường (luân chuyển lòng vòng, chia nhỏ) và lập **Báo cáo Giao dịch Đáng ngờ (STR)** gửi Cục PCRT. | Lưu bền vững **SQLite WAL** (`transactions_journal`, `freeze_dispatches`, `audit_chain`) + API `GET /api/v1/compliance/str-report` tự động xuất gói hồ sơ **STR JSON** đầy đủ bằng chứng đồ thị và xác nhận toàn vẹn chuỗi băm. |
| **4. Nghị định 53/2022/NĐ-CP** *(Hướng dẫn Luật An ninh mạng)* | Dữ liệu người dùng và dữ liệu tài chính tại Việt Nam phải được lưu trữ **nội địa (Data Localization)**, không gửi thông tin khách hàng ra máy chủ đám mây nước ngoài. | Thiết kế **100% On-Premise / Self-hosted Docker** (`Dockerfile` + `docker-compose.yml`), không gọi bất kỳ API AI/Cloud nước ngoài nào; mô hình `IsolationForest` huấn luyện và suy luận hoàn toàn nội bộ. |

---

## 1.6. Tóm Tắt Chương 1 Trong 5 Ý Cốt Lõi

1. Thanh toán VietQR/NAPAS 24/7 chỉ mất 1–2 giây và không thể đảo ngược → hệ thống AML bắt buộc phải phản hồi dưới **SLA 100 ms**.
2. Sau QĐ 2345/QĐ-NHNN, tội phạm chuyển sang **Smurfing (`7–9.99 triệu`) qua tài khoản rác (Mule)** và **Rửa tiền vòng tròn** với tốc độ tẩu tán chỉ **60–180 giây**.
3. SQL RDBMS không phù hợp cho truy vết nhiều tầng vì bùng nổ `SELF-JOIN` theo cấp số mũ (`94.64 ms` ở 5-Hop so với `12.22 ms` của GraphShield).
4. Phân biệt rạch ròi 3 nhóm đối tượng: **Tội phạm (`BLOCK_AND_FREEZE`)**, **Nạn nhân bị thao túng (`PROTECTIVE_HOLD`)**, và **Cửa hàng/Chuỗi bán lẻ thật (`MERCHANT_WHITELIST` → `ALLOW`, 0% chặn nhầm)**.
5. Mọi lớp mã hóa, phân quyền, kiểm toán và đóng gói Docker của GraphShield đều bám chặt 4 khung pháp lý Việt Nam: **QĐ 2345, NĐ 13, Luật PCRT 14/2022 và NĐ 53**.

---

> 👉 **Tiếp theo: [Chương 2: Toán Học, 4 Thuật Toán Đồ Thị & Học Máy IsolationForest — Tính Tay Từng Con Số](02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md)**
