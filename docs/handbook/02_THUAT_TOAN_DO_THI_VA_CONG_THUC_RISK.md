# Chương 2: Toán Học, 4 Thuật Toán Đồ Thị & Học Máy IsolationForest — Tính Tay Từng Con Số

> **Mục tiêu Chương 2:** Giúp bạn hiểu tận gốc **tất cả 4 cơ chế phát hiện gian lận** nằm trong [`graphshield/engine.py`](../../graphshield/engine.py) mà không cần có nền tảng toán cao cấp. Mọi công thức đều được **tính tay từng bước bằng số học đơn giản** và đối chiếu khớp 100% với điểm số thật hiển thị trên giao diện Web GraphShield!

---

## 2.1. Cách GraphShield "Nhìn" Dòng Tiền: Đồ Thị Thời Gian Trong RAM

Thay vì nhét giao dịch vào 1 bảng phẳng như Excel/SQL, lớp **`TemporalTransactionGraph`** (`graphshield/engine.py:89`) biểu diễn hệ thống ngân hàng dưới dạng một **Đồ thị Có hướng Đa cạnh theo Thời gian** $G_t = (V, E_t)$:

- **Tập Đỉnh $V$ (`self.nodes` — kiểu `Dict[str, AccountNode]`):** Mỗi tài khoản ngân hàng là 1 đỉnh mang theo hồ sơ: `account_id`, `owner_name`, `bank_code`, `kyc_status`, `account_age_days`, `balance`, `is_whitelisted_merchant`, `status` (`ACTIVE`/`FROZEN`).
- **Tập Cạnh có hướng $E$ (`self.edges` — kiểu `List[TransactionEdge]`):** Mỗi giao dịch chuyển tiền là 1 mũi tên $e = (u \to v, a, \tau, c)$ với $u$ là nguồn, $v$ là đích, $a$ là số tiền (VND), $\tau$ là thời điểm (Unix timestamp tính bằng giây), $c$ là kênh (`VietQR`, `NAPAS247`, `INTERNAL`).
- **Hai "Danh bạ tốc độ cao" trong RAM (Adjacency Lists):**
  - `self.out_adj[u]`: danh sách tất cả giao dịch **chuyển đi** từ tài khoản `u`.
  - `self.in_adj[v]`: danh sách tất cả giao dịch **chuyển đến** tài khoản `v`.
  - Nhờ lưu bằng Hash Map (`dict`), muốn hỏi *"Tài khoản `MULE_1` vừa gửi tiền cho ai?"*, máy tính chỉ mất **`O(1)`** (truy cập thẳng địa chỉ RAM) thay vì quét cả bảng hàng triệu dòng như SQL!

### Cửa sổ Thời gian Trượt (Sliding Time Window = 300 giây)
Hàm `_get_active_edges()` (`engine.py:257–262`) lọc lấy các cạnh thỏa mãn:

```text
timestamp >= ref_t - 300.0   (tức chỉ giữ các giao dịch trong 5 phút gần nhất!)
```

- **Tại sao là 300 giây (5 phút)?** Vì tội phạm tẩu tán tiền qua tài khoản rác chỉ mất `60–180 giây`. Cửa sổ 5 phút vừa đủ bắt trọn toàn bộ chuỗi lừa đảo, vừa giữ số cạnh đang xét luôn nhỏ gọn để độ trễ đánh giá nằm gọn dưới SLA `100 ms`.
- **Bảo vệ chống tràn RAM (Bounded-Memory Compaction):** Sau mỗi 1.000 giao dịch hoặc khi vượt `50.000` cạnh, hàm `compact_expired_edges()` (`engine.py:181–204`) tự động dọn sạch các cạnh cũ quá `3.600 giây` (1 giờ) để server chạy 24/7 không bao giờ bị lỗi hết RAM (OOM).

---

## 2.2. Cơ Chế 1: Phát Hiện Smurfing Fan-out → Fan-in Né QĐ 2345

> **Code nguồn:** `TemporalTransactionGraph.detect_smurfing_fanout_fanin()` ([`graphshield/engine.py#L272-L368`](../../graphshield/engine.py#L272-L368))

### Trực giác đời thường
Nếu một người bình thường đi siêu thị, họ trả tiền cho WinMart+ rồi tiền nằm ở WinMart+. Nhưng trong một vụ **Smurfing**, dòng tiền tạo thành **hình thoi 2 nhịp (2-hop)**:
- **Nhịp 1 (Fan-out — Phân tán):** Từ 1 nguồn `src` bắn ra **ít nhất 3 lệnh** rơi đúng vào "vùng nhạy cảm né QĐ 2345" (`7.000.000 <= amount < 10.000.000 VND`) tới các tài khoản đích **không phải Merchant hợp lệ**.
- **Nhịp 2 (Fan-in — Hội tụ):** Từ những tài khoản trung gian (`m_id`) đó, trong vòng **0 đến 300 giây**, tiền lập tức bị chuyển tiếp về **cùng 1 tài khoản trùm (`agg_id`)** với giá trị mỗi nhánh giữ lại từ **`80%` đến `105%`** số tiền vừa nhận (`0.80 * e1.amount <= e2.amount <= 1.05 * e1.amount`).
- **Kiểm tra Bảo toàn dòng tiền (Flow Conservation):** Nếu có **ít nhất 3 nhánh trung gian** cùng đổ về `agg_id` và tỷ lệ:
  ```text
  Flow Conservation = (Tổng tiền gom về Trùm) / (Tổng tiền nguồn phát ra)  nằm trong [0.80, 1.05]
  ```
  → Kết luận ngay: **Ổ Smurfing hoàn chỉnh (`FULL_FANOUT_FANIN`)**!

### Chế độ Cảnh báo Sớm (`PRE_AGGREGATION_SMURFING`)
*Câu hỏi hay:* Thế nếu kẻ gian mới chỉ làm xong Nhịp 1 (chị Hoa vừa chuyển tiền tới 3 tài khoản rác mới mở `< 15 ngày` hoặc `UNVERIFIED`/`FAKE_ID`/`BASIC`), còn **chưa kịp gom về Trùm** thì sao?
- Đoạn code dòng `338–366` lập tức kích hoạt nhánh **`PRE_AGGREGATION_SMURFING`**! GraphShield phát cảnh báo `DANGER` ngay khi thấy 3 tài khoản rác nhận tiền sát ngưỡng 10 triệu, giúp ngân hàng chặn đứng **trước cả khi bước gom tiền kịp xảy ra**.

### Ví dụ tính tay trên Kịch bản 2 (`smurfing`)
Dữ liệu chính xác từ [`graphshield/scenarios.py#L82-L106`](../../graphshield/scenarios.py#L82-L106):

| Bước | Giao dịch | Từ → Đến | Số tiền (VND) | Thời điểm | Độ trễ giữ tiền `dt = t2 - t1` | Tỷ lệ giữ lại từng nhánh |
| :---: | :--- | :--- | ---: | :---: | :---: | :---: |
| Fan-out 1 | `TX-S01` | `VICTIM_HOA → MULE_1` | `9.500.000` | `t + 10s` | — | — |
| Fan-out 2 | `TX-S02` | `VICTIM_HOA → MULE_2` | `9.800.000` | `t + 18s` | — | — |
| Fan-out 3 | `TX-S03` | `VICTIM_HOA → MULE_3` | `9.200.000` | `t + 26s` | — | — |
| Fan-out 4 | `TX-S04` | `VICTIM_HOA → MULE_4` | `9.600.000` | `t + 35s` | — | — |
| Fan-in 1 | `TX-S05` | `MULE_1 → MASTER_ATM` | `9.450.000` | `t + 72s` | `72 - 10 = 62s` (`<= 300s`) | `9.45 / 9.50 = 99.47%` |
| Fan-in 2 | `TX-S06` | `MULE_2 → MASTER_ATM` | `9.750.000` | `t + 84s` | `84 - 18 = 66s` (`<= 300s`) | `9.75 / 9.80 = 99.49%` |
| Fan-in 3 | `TX-S07` | `MULE_3 → MASTER_ATM` | `9.150.000` | `t + 96s` | `96 - 26 = 70s` (`<= 300s`) | `9.15 / 9.20 = 99.46%` |
| Fan-in 4 | `TX-S08` | `MULE_4 → MASTER_ATM` | `9.550.000` | `t + 105s` | `105 - 35 = 70s` (`<= 300s`) | `9.55 / 9.60 = 99.48%` |

- **Tổng Fan-out:** `9.500.000 + 9.800.000 + 9.200.000 + 9.600.000 = 38.100.000 VND`.
- **Tổng Fan-in:** `9.450.000 + 9.750.000 + 9.150.000 + 9.550.000 = 37.900.000 VND`.
- **Bảo toàn luồng (`flow_conservation`):** `37.900.000 / 38.100.000 = 0.9948` (`99.48%`, nằm gọn trong `[0.80, 1.05]`).
- **Độ trễ lớn nhất (`max_relay_seconds`):** `max(62, 66, 70, 70) = 70.0 giây`.
- **Kết quả phân vai của Cơ chế 1:**
  - `smurf_victims = {"VICTIM_HOA"}` → Sẽ nhận quyết định nhân văn **`PROTECTIVE_HOLD`** (bảo vệ tiền, không khóa oan như tội phạm).
  - `smurf_mules = {"MULE_1", "MULE_2", "MULE_3", "MULE_4"}` → Gán `S_Pattern = 100`.
  - `smurf_bosses = {"MASTER_ATM"}` → Gán `S_Pattern = 100`.

---

## 2.3. Cơ Chế 2: Thuật Toán Tarjan's SCC Lặp Bắt Rửa Tiền Vòng Tròn (`O(|V| + |E|)`)

> **Code nguồn:** `TemporalTransactionGraph.detect_tarjan_cycles()` ([`graphshield/engine.py#L373-L525`](../../graphshield/engine.py#L373-L525))

### Ẩn dụ "Phố một chiều" để hiểu Tarjan's SCC trong 30 giây
Hãy tưởng tượng bạn đi bộ khám phá một khu phố toàn đường một chiều:
- Mỗi khi bước tới một ngã tư mới `v`, bạn viết lên mặt đường **2 con số bằng phấn**:
  1. `indices[v]` *(Số thứ tự khám phá)*: Bạn đến ngã tư này ở bước thứ mấy (0, 1, 2, 3...). Số này không bao giờ đổi.
  2. `lowlink[v]` *(Ngã tư cũ nhất quay về được)*: Từ `v` đi theo đường một chiều, số thứ tự **nhỏ nhất** của ngã tư đang nằm trên hành trình (`on_stack`) mà bạn có thể quay ngược lại được.
- Ban đầu `lowlink[v] = indices[v]`. Bạn vừa đi vừa ghi tên các ngã tư đã đi qua vào một cuốn sổ xếp chồng (`tarjan_stack`).
- Nếu từ `v` bạn thấy một con đường dẫn thẳng về một ngã tư `w` **vẫn đang có mặt trong sổ (`on_stack`)** → Chúc mừng, bạn vừa khép kín 1 vòng tròn! Bạn hạ `lowlink[v] = min(lowlink[v], indices[w])` và truyền tin ngược về các ngã tư cha.
- Khi rời khỏi 1 ngã tư `v`, nếu thấy `lowlink[v] == indices[v]` thì `v` chính là **"cổng gốc" của một vòng khép kín (SCC — Strongly Connected Component)**. Rút tất cả các ngã tư từ đỉnh sổ xuống tới `v` là gom trọn 100% thành viên trong ổ rửa tiền vòng tròn!

### Truy vết từng bước trên Kịch bản 3 (`circular`)
Đồ thị Kịch bản 3 (`scenarios.py:108–124`):
`CIR_A (VCB) --248M--> CIR_B (MB) --245M--> CIR_C (TCB) --242M--> CIR_D (VPB) --240M--> CIR_A`

| Bước | Đỉnh đang thăm | `indices` | `lowlink` ban đầu | Hành động kế tiếp | `tarjan_stack` | `lowlink` sau khi lan truyền |
| :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | `CIR_A` | `0` | `0` | Đi sang `CIR_B` | `[A]` | — |
| 2 | `CIR_B` | `1` | `1` | Đi sang `CIR_C` | `[A, B]` | — |
| 3 | `CIR_C` | `2` | `2` | Đi sang `CIR_D` | `[A, B, C]` | — |
| 4 | `CIR_D` | `3` | `3` | Thấy cạnh `D → A`, mà `A` đang trong `on_stack` (`indices[A]=0`)! | `[A, B, C, D]` | **`lowlink[D] = min(3, 0) = 0`** |
| 5 | Lui từ `D` về `C` | — | — | `lowlink[D] != indices[D]` → không pop. Truyền về cha `C` | `[A, B, C, D]` | **`lowlink[C] = min(2, 0) = 0`** |
| 6 | Lui từ `C` về `B` | — | — | Truyền về cha `B` | `[A, B, C, D]` | **`lowlink[B] = min(1, 0) = 0`** |
| 7 | Lui từ `B` về `A` | — | — | **`lowlink[A] == indices[A] == 0`**! Rút sổ đến `A`! | `[]` | **Thu được SCC = `[D, C, B, A]` (4 đỉnh!)** |

### Kiểm tra Tỷ lệ bảo toàn giá trị (Value Retention) chống báo nhầm giao dịch thường
Sau khi rút được SCC, GraphShield kiểm tra điều kiện dòng tiền rửa tiền (`engine.py:505–506`):
```text
value_retention = min_amount / max_amount = 240.000.000 / 248.000.000 = 0.9677 (96.77%)
dissipation_pct = (1 - 0.9677) * 100%     = 3.23%  (hao hụt phí rửa tiền cực nhỏ!)
```
Vì `value_retention >= 0.80` (80%) và `max_amount >= 1.000.000 VND`, vòng tròn 4 ngân hàng (`VCB, MB, TCB, VPB`) lập tức bị kết tội **`TARJAN_CYCLE_LAYERING`**! Nếu là 3 người bạn ăn nhậu chuyển tiền qua lại lặt vặt (người gửi 2 triệu, người gửi 100k → `retention = 5% < 80%`), thuật toán sẽ bỏ qua, **không báo nhầm**!

### Tại sao bản Production v4.0 phải viết Tarjan KHÔNG ĐỆ QUY (Iterative Explicit Stack)?
- **Rủi ro của code đệ quy (`def strongconnect(v): strongconnect(w)`):** Python giới hạn độ sâu ngăn xếp đệ quy mặc định là **1.000 tầng** (`sys.getrecursionlimit()`). Nếu tội phạm hoặc tin tặc tạo một chuỗi giao dịch sâu **2.500 bước** (`DEEP_0000 → DEEP_0001 → ... → DEEP_2499 → DEEP_0000`), thuật toán Tarjan đệ quy thông thường sẽ **nổ lỗi `RecursionError` và làm sập toàn bộ dịch vụ chống gian lận!**
- **Giải pháp Production trong `engine.py:410–446`:** Thay vì nhờ call-stack của Python, GraphShield tự tạo một danh sách khung ngăn xếp tường minh `call_stack: List[[vertex, neighbor_list, next_neighbor_idx]]` nằm trên Heap RAM và chạy bằng vòng lặp `while call_stack:`.
- Ngoài ra, nếu một SCC khổng lồ có `len(scc) > 32` đỉnh (dòng `454–482`), hệ thống báo cáo trực tiếp SCC trong `O(|SCC|)` thay vì liệt kê chu trình sơ cấp — đảm bảo **miễn nhiễm tuyệt đối cả `RecursionError` lẫn bùng nổ tổ hợp**. (Đã được kiểm chứng bằng bài test `test_iterative_tarjan_handles_2500_deep_cycle_without_recursion_error`!).

---

## 2.4. Cơ Chế 3: Động Học Rút Ruột (`Drain Velocity`) & Lá Chắn Merchant Whitelist

> **Code nguồn:** `compute_drain_velocity()` ([`engine.py#L530-L587`](../../graphshield/engine.py#L530-L587)) & `_is_protected_merchant()` ([`engine.py#L264-L267`](../../graphshield/engine.py#L264-L267))

### Bài toán hóc búa nhất trong thực tế ngân hàng: Quán cà phê vs Tài khoản Trùm!
Hãy nhìn hình dáng đồ thị của **Highlands Coffee** vào 8 giờ sáng và **Tài khoản Trùm `MASTER_ATM`** lúc đang gom tiền lừa đảo:
- Cả hai đều có **hàng loạt mũi tên từ rất nhiều tài khoản khác nhau chĩa vào (High Fan-in)**!
- Nếu chỉ viết luật ngây thơ *"Hễ tài khoản nào nhận nhiều giao dịch liên tiếp trong 5 phút là khóa!"* → Bạn sẽ **khóa nhầm toàn bộ chuỗi Highlands Coffee, WinMart+, Circle K**, gây thiệt hại hàng tỷ đồng và khủng hoảng truyền thông cho ngân hàng!

### GraphShield phân biệt rạch ròi bằng 3 thước đo Động học & Pháp lý

1. **Tỷ lệ rút ruột (`Drain Rate` — $D_r$):**
   ```text
   Drain Rate = Tổng tiền chuyển ra (outflow) / Tổng tiền nhận vào (inflow)   (trong cửa sổ 300s)
   ```
   - **Tài khoản rác (`MULE_1`):** Nhận `9.500.000 đ` từ chị Hoa → xả ngay `9.450.000 đ` sang `MASTER_ATM` → **`Dr = 9.45 / 9.50 = 99.47%`**.
   - **Highlands Coffee (`MERCH_HIGHLANDS`):** Nhận `8` giao dịch VietQR tổng `10.278.000 đ` (kể cả đơn catering `9.500.000 đ` sát ngưỡng 10 triệu!) nhưng không chuyển tẩu tán đi đâu (`outflow = 0`) → **`Dr = 0.0%`**.

2. **Thời gian nắm giữ tối thiểu (`Min Holding Time` — $H_t$):**
   ```text
   H_t = min { t_out - t_in  |  t_out >= t_in }
   ```
   - **Tối ưu thuật toán `bisect_left` (`engine.py:555–563`):** Nếu làm ngây thơ bằng 2 vòng lặp lồng nhau (`for e_in in ins: for e_out in outs:`), tài khoản bận rộn với 500 giao dịch vào và 500 giao dịch ra sẽ tốn `500 × 500 = 250.000` phép tính (`O(d_in · d_out)`). GraphShield sắp xếp mảng mốc thời gian ra `out_ts` một lần rồi dùng **tìm kiếm nhị phân `bisect.bisect_left(out_ts, e_in.timestamp)`**, kéo độ phức tạp xuống còn **`O(d_in log d_out)`** — nhanh hơn hàng chục lần!
   - Trên `MULE_1`: `t_in = t + 10s`, `t_out = t + 72s` → **`H_t = 62.0 giây`** (nhỏ hơn rất nhiều so với ngưỡng báo động `180 giây`!).

3. **Lá chắn Miễn trừ Doanh nghiệp (`_is_protected_merchant` — `engine.py:264–267`):**
   ```python
   def _is_protected_merchant(self, node: AccountNode) -> bool:
       return node.is_whitelisted_merchant or (
           node.kyc_status == "ENTERPRISE" and node.account_age_days >= 180
       )
   ```
   Khi `_is_protected_merchant(node)` trả về `True` (và tài khoản không tham gia chu trình rửa tiền `s_pattern == 0`):
   - `S_KYC = 0.0`, `S_Velocity = 0.0`, `S_Centrality` giới hạn tối đa `35.0`, xác suất ML giới hạn `<= 0.12`.
   - Tổng điểm rủi ro bị chặn trần tối đa `12/100` và luôn trả quyết định **`ALLOW`**.
   - **Kết quả thực nghiệm:** `0/10` chuỗi bán lẻ lớn bị chặn nhầm (**Merchant Whitelist FPR = 0.0%**).

---

## 2.5. Cơ Chế 4: Công Thức Điểm Rủi Ro Tổng Hợp (Explainable AI) & Học Máy `IsolationForest`

> **Code nguồn:** `evaluate_all_risks()` ([`graphshield/engine.py#L592-L791`](../../graphshield/engine.py#L592-L791)) & `_get_shared_ml_model()` ([`engine.py#L41-L86`](../../graphshield/engine.py#L41-L86))

### Tại sao không dùng "Hộp đen Deep Learning" mà dùng Công thức Minh bạch + `IsolationForest`?
Trong ngành ngân hàng, nếu bạn khóa tài khoản của một khách hàng và họ khiếu nại lên Ngân hàng Nhà nước, bạn **không thể trả lời** *"Vì mạng nơ-ron sâu bảo thế!"*. Luật yêu cầu **Explainability (Khả năng giải thích từng lý do)** — biết rõ bao nhiêu điểm đến từ cấu trúc đồ thị, bao nhiêu từ KYC, bao nhiêu từ tốc độ rút tiền.

### Công thức Điểm Rủi ro Tổng hợp (`0` đến `99` điểm)

```text
Risk_raw = 0.40 * S_Pattern  +  0.25 * S_KYC  +  0.20 * S_Velocity  +  0.15 * S_Centrality
```

Cộng thêm cơ chế **Cộng hưởng Học máy (ML Boost — `engine.py:747–748`)**:
- Nếu không phải Merchant được bảo vệ **VÀ** `ml_anomaly_prob >= 0.70` **VÀ** `S_Pattern > 0` → cộng thêm **`+4.0` điểm** (chặn trần tối đa `99`).

#### Chi tiết thang điểm từng thành phần (mỗi thành phần từ `0` đến `100`):

1. **`S_Pattern` (Trọng số 40% — Tối đa 40 điểm quy đổi):**
   - Là Trùm Smurfing (`smurf_bosses`), Tài khoản rác (`smurf_mules`), hoặc thuộc Chu trình Tarjan (`cycle_nodes`) → **`100.0`**.
   - Là Nạn nhân nghi vấn phát tán (`smurf_victims`) → **`55.0`**.
   - Không dính mẫu hình bất thường → **`0.0`**.

2. **`S_KYC` (Trọng số 25% — Tối đa 25 điểm quy đổi):**
   - Nếu là Merchant Whitelist → **`0.0`**.
   - Ngược lại, cộng dồn (tối đa `100.0`):
     - `FAKE_ID` / `UNVERIFIED` / `UNVERIFIED_BASIC`: **`+65.0`**; `BASIC`: **`+45.0`**; `VERIFIED_CHIP`: **`+0.0`**.
     - Tuổi tài khoản `< 15 ngày`: **`+35.0`**; `< 45 ngày`: **`+25.0`**; `>= 45 ngày`: **`+0.0`**.

3. **`S_Velocity` (Trọng số 20% — Tối đa 20 điểm quy đổi):**
   - Nếu là Merchant Whitelist → **`0.0`**.
   - `Drain Rate >= 90%` VÀ `Holding Time <= 180s` → **`100.0`** (`HIGH_DRAIN_VELOCITY`).
   - Trùm Smurfing có `in_degree >= 3` → **`90.0`** (`RAPID_FANIN_BURST`).
   - Thành viên Chu trình Tarjan có `Drain Rate >= 80%` (kể cả nút khởi phát `CIR_A` nơi `t_out < t_in` nên `ht = None`) → **`90.0`** (`CYCLE_ROUNDTRIP_TURNAROUND`).
   - `Drain Rate >= 80%` VÀ `Holding Time <= 300s` → **`75.0`**.
   - Nạn nhân Smurfing có `out_degree >= 3` → **`40.0`**.

4. **`S_Centrality` (Trọng số 15% — Tối đa 15 điểm quy đổi):**
   ```text
   deg_ratio    = (in_degree + out_degree) / max_deg_trong_cua_so
   S_Centrality = min(100.0,  round(deg_ratio * 65.0 + min(35.0, bank_diversity * 9.0), 1))
   ```
   *(Trong đó `bank_diversity` là số ngân hàng khác nhau giao tiếp với nút đó, tính cả chính ngân hàng của nó. Riêng Merchant Whitelist được giới hạn trần `S_Centrality <= 35.0`.)*

### Bảng Ngưỡng Ra Quyết Định (`decision` — `engine.py:752–762`)

| Điều kiện ưu tiên (từ trên xuống dưới) | Quyết định (`decision`) | Ý nghĩa nghiệp vụ |
| :--- | :---: | :--- |
| Merchant Whitelist và `S_Pattern == 0` | **`ALLOW`** *(điểm ≤ 12)* | Miễn trừ doanh nghiệp hợp lệ, cho qua tức thì |
| Nằm trong `smurf_victims` (nhưng không phải mule/boss) | **`PROTECTIVE_HOLD`** | Tạm giữ bảo vệ tiền nạn nhân + gọi điện xác nhận |
| `total_score >= 75` | **`BLOCK_AND_FREEZE`** | Chặn giao dịch & đưa vào danh sách phong tỏa khẩn cấp NAPAS |
| `50 <= total_score < 75` | **`CHALLENGE_BIOMETRIC`** | Bắt buộc quét khuôn mặt đối khớp CCCD gắn chip QĐ 2345 |
| `total_score < 50` | **`ALLOW`** | Giao dịch sạch, duyệt thanh toán ngay |

### Học Máy `IsolationForest` hoạt động như thế nào trong GraphShield?
Trong `_get_shared_ml_model()` (`engine.py:41–86`), một mô hình **Singleton `IsolationForest`** (khởi tạo 1 lần duy nhất, an toàn đa luồng với `_ML_INIT_LOCK`, gồm **80 cây quyết định ngẫu nhiên**, `contamination=0.04`, `random_state=2345`) được huấn luyện trên **460 hồ sơ hành vi bình thường** (400 khách hàng P2P + 60 Merchant VietQR).

Mỗi tài khoản đang hoạt động được trích xuất thành một **vector 7 đặc trưng (7-D Feature Vector)** (`engine.py:634–644`):
1. `in_degree` (số giao dịch nhận)
2. `out_degree` (số giao dịch gửi)
3. `min(drain_rate, 1.5)` (tỷ lệ rút ruột)
4. `inv_ht = 1 / (1 + H_t / 60)` (nghịch đảo thời gian giữ tiền: giữ càng ngắn thì chỉ số này càng gần `1.0`)
5. `near_2345_count / total_deg` (tỷ lệ giao dịch nằm trong dải `7M–10M` né QĐ 2345)
6. `young_flag` (`1.0` nếu `< 15 ngày`, `0.4` nếu `< 45 ngày`, `0.0` nếu lớn hơn)
7. `bank_diversity` (mức độ nhảy liên ngân hàng)

`IsolationForest.decision_function(feat_arr)` trả ra điểm `s` (càng âm nghĩa là càng dị biệt). GraphShield đưa qua hàm Sigmoid `prob = 1 / (1 + exp(10 * s))` để biến thành **xác suất dị biệt `ml_anomaly_prob` trong khoảng `[0.01, 0.99]`**. Khi `ml_anomaly_prob >= 0.70` (ví dụ `MASTER_ATM` đạt `0.708`), hệ thống kích hoạt `+4` điểm cộng hưởng!

---

## 2.6. Bảng Tính Tay Đầy Đủ 6 Tài Khoản Tiêu Biểu (Khớp 100% Với Code Chạy Thật!)

Bạn có thể tự kiểm chứng từng phép nhân dưới đây bằng máy tính bỏ túi — kết quả khớp tuyệt đối với kết quả chạy của `TemporalTransactionGraph`:

| Tài khoản (Kịch bản) | Tính từng thành phần (`0–100`) | Phép nhân trọng số (`0.40·P + 0.25·K + 0.20·V + 0.15·C`) | ML Prob & Boost | **Điểm cuối & Quyết định** |
| :--- | :--- | :--- | :---: | :---: |
| **`USER_AN`** *(Normal)* | `P=0`, `K=0` (Chip, 450d), `V=0`, `C = (2/2)*65 + 3*9 = 92.0` | `0 + 0 + 0 + 0.15*(92.0) = 13.8` | `0.428` *(không boost)* | **`14/100` → `ALLOW`** |
| **`MERCH_HIGHLANDS`** *(Whitelist)* | `P=0`, `K=0`, `V=0` (Dr=0%), `C` bị trần `35.0` vì Whitelist | `0 + 0 + 0 + 0.15*(35.0) = 5.25` | `0.120` *(trần WL)* | **`5/100` → `ALLOW`** |
| **`VICTIM_HOA`** *(Smurfing)* | `P=55`, `K=0` (Chip, 850d), `V=40`, `C = (4/4)*65 + min(35, 5*9) = 100.0` | `22.0 + 0 + 8.0 + 15.0 = 45.0` | `0.657` *(không boost)* | **`45/100` → `PROTECTIVE_HOLD`** |
| **`MULE_1`** *(Smurfing)* | `P=100`, `K=65+35=100` (UNVERIFIED, 3d), `V=100` (Dr=99.5%, Ht=62s), `C=(2/4)*65 + 3*9 = 59.5` | `40.0 + 25.0 + 20.0 + 8.925 = 93.925` | `0.649` *(không boost)* | **`94/100` → `BLOCK_AND_FREEZE`** |
| **`MASTER_ATM`** *(Smurfing)* | `P=100`, `K=65+35=100` (FAKE_ID, 11d), `V=90` (Fan-in 4 nguồn), `C=(4/4)*65 + 35 = 100.0` | `40.0 + 25.0 + 18.0 + 15.0 = 98.0` | `0.708 >= 0.70` → **`+4.0`**, trần `99` | **`99/100` → `BLOCK_AND_FREEZE`** |
| **`CIR_B`** *(Circular)* | `P=100`, `K=45+25=70` (BASIC, 24d), `V=100` (Dr=98.8%, Ht=35s), `C=(2/2)*65 + 3*9 = 92.0` | `40.0 + 17.5 + 20.0 + 13.8 = 91.3` | `0.598` *(không boost)* | **`91/100` → `BLOCK_AND_FREEZE`** |

*(Ghi chú thêm cho Kịch bản 3: `CIR_A` có `V=90` nhờ luật `CYCLE_ROUNDTRIP_TURNAROUND` nên đạt `40 + 17.5 + 18 + 13.8 = 89.3` → **`89/100`**; `CIR_D` là `UNVERIFIED` 12 ngày nên `K=100` đạt `40 + 25 + 20 + 13.8 = 98.8` → **`99/100`**. Toàn bộ 4 nút trong vòng tròn đều vượt ngưỡng `>= 75` và bị `BLOCK_AND_FREEZE`!)*

---

## 2.7. Kết Quả Kiểm Chứng Độ Chính Xác Trên 5.000 Giao Dịch

Khi chạy toàn bộ 4 cơ chế trên tập mô phỏng `data/simulated_vietqr_napas_5000.csv` (`725` tài khoản gồm `15` ổ Smurfing = `75` tài khoản tội phạm, `10` ổ Rửa tiền vòng tròn = `40` tài khoản tội phạm, `10` chuỗi Merchant lớn và `600` khách hàng bình thường):

- **Tổng thể:** `TP = 115`, `FP = 0`, `FN = 0`, `TN = 610` → **Precision = 100.0% · Recall = 100.0% · F1-Score = 100.0% · FPR = 0.0%**.
- **Chống chặn nhầm doanh nghiệp:** `0 / 10` chuỗi bán lẻ bị báo nhầm (**Merchant Whitelist FPR = 0.0%**).
- **Hiệu năng vận hành:** Tốc độ nạp cạnh đạt **`111.914,7 TPS`**, đánh giá streaming đạt **`9.938,6 TPS`**, độ trễ trung bình cửa sổ **`27.95 ms`** (P95 = **`33.14 ms`** — thấp hơn hơn 3 lần so với trần SLA `100 ms`).

---

> 👉 **Tiếp theo: [Chương 3: Kiến Trúc Bảo Mật, Lưu Trữ Bền Vững & Hạ Tầng Production v4.0](03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md)**
