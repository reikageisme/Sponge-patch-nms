# BẢN NHÁP đăng ký trước: phiên GPU (soạn 04/12/2026)

**Trạng thái: NHÁP, CHƯA có hiệu lực.** Trả lời phần GPU của góp ý số 6. Có hiệu lực khi: (1) đã có máy GPU đạt yêu cầu dưới đây,
(2) smoke công cụ khóa `studies/gpu/lock_gpu.py` trên chính máy đó đã qua (lock → verify → unlock, trạng thái sau = trước), (3) các mục
"CHỜ CHỐT" được điền theo máy thật, đổi tên thành `PREREG_GPU_<ngày>.md`, commit và tạo tag `prereg-gpu-<ngày>` TRƯỚC smoke runner.
Tác giả đã đồng ý soạn bản nháp này (chat 04/12: "ok soạn PREREG GPU luôn đi"); việc thuê máy do tác giả làm.

**Đã thấy dữ liệu:** toàn bộ phiên CPU (đơn lõi 24/11, 28/11, xác nhận 03/12, nhiều lõi 04/12). Dự đoán không mù.

## Lý do
Mọi số thời gian của bài đo trên CPU. Mô hình Amdahl của bài (H4) dự đoán: khi forward ngắn lại mà phần tăng của NMS không ngắn theo,
tỷ phần NMS và hiệu ứng tương đối của tấn công tăng. Phiên nhiều lõi 04/12 xác nhận điều đó cho CPU (forward 265 → 94 ms, Δt_NMS giữ
7,4-11,0 ms). Trên GPU cả forward lẫn NMS thư viện (kernel CUDA của torchvision) đều nhanh hơn, nên hướng của hiệu ứng tương đối không
suy ra được từ dữ liệu CPU: đó là câu hỏi của phiên này. NMS vòng lặp trên GPU phải đồng bộ host-thiết bị ở mỗi vòng (`.item()`), nên
được dự đoán là trường hợp xấu nhất.

## Yêu cầu máy (kiểm trước khi thuê / trước tag)
- GPU NVIDIA có compute capability ≥ 7.0 (Volta trở lên: T4, L4, A10, RTX 20xx/30xx/40xx…), được PyTorch bản phát hành hiện hành hỗ trợ,
  driver cho phép `nvidia-smi -lgc` (khóa xung SM). Một GPU, không chia sẻ với người dùng khác (không MIG, không vGPU chia thời gian).
- Linux, quyền root qua `sudo -n` (khóa xung GPU, ghim CPU, đọc page fault), SSH bằng khóa. Máy ảo nguyên GPU (passthrough) hoặc máy chủ riêng;
  không dùng container dùng chung (không khóa được xung).
- ≥ 4 vCPU, ≥ 16 GB RAM, ≥ 20 GB đĩa. Python 3.12 + venv; torch/torchvision bản CUDA cùng số phiên bản với venv trên máy AMD
  (ghi `pip freeze`; nếu không có đúng bản CUDA thì ghi khác biệt vào DEVIATIONS trước smoke).
- CHỜ CHỐT theo máy thật: tên GPU, driver, CUDA, xung SM/bộ nhớ mục tiêu, CPU host, `HOST_CPU` (mặc định 2), có khóa được xung CPU
  hay không (`CPU_KHZ`).
- Cách chọn xung SM mục tiêu (trong smoke công cụ, trước tag): đi xuống từ xung SM lớn nhất trong `nvidia-smi -q -d SUPPORTED_CLOCKS`
  (ứng với xung bộ nhớ mục tiêu); giá trị đầu tiên qua `verify --seconds 60` ba lần liên tiếp là mục tiêu. `auto` (Default Applications
  Clocks) chỉ là phương án dự phòng, vì trên một số GPU nó rất thấp (T4: 585 MHz so với 1590 MHz tối đa). Ghi mọi lần thử vào DEVIATIONS.
  Runner nhận giá trị chốt qua biến `GPU_SM`, `GPU_MEM` (MHz hoặc `none`) và gọi `lock_gpu.py lock $GPU_SM --mem $GPU_MEM`.

## Đầu vào
Giải nén `inputs_confirm_20261201.tar` (315 MB, sha256 5c71b82a193f67ad2e797171aad0c0c1308ef7197f6b65f82c2ad3056e6a433a, ở laptop Ubuntu
`D:/Sponge-patch-study/transfer/`, xem `docs/HANDOFF_20261201_LAPTOP_UBUNTU.md`), kiểm `sha256sum -c INPUTS_SHA256.txt`, tạo liên kết
`outputs`, `yolov8n.pt` như HANDOFF mục 8. Runner tự kiểm SHA-256 của trọng số YOLOv5s và từng nhiễu loạn (fail-closed).

## Môi trường đo
- FP32; tắt TF32 (matmul và cuDNN) và `cudnn.benchmark` (`studies/gpu/gpu_common.setup_device`); batch 1.
- Khóa xung GPU: `lock_gpu.py lock $GPU_SM --mem $GPU_MEM` (giá trị chốt ở mục Yêu cầu máy; `none` nếu GPU không cho khóa xung bộ nhớ); persistence mode bật trong phiên.
  Cổng trước/sau mỗi thí nghiệm (`lock_gpu.py verify --seconds 10`, tải matmul CUDA): mọi mẫu SM trong ±1% mục tiêu, ≥ 90% mẫu bận ≥ 90%,
  không mẫu nào bị hạ xung vì công suất/nhiệt (và xung bộ nhớ trong ±1% nếu khóa). Trượt cổng → dừng thí nghiệm đó, ghi DEVIATIONS.
- Luồng host: ghim vào một CPU (`SPONGE_PROFILES={"P1_cpu2":[HOST_CPU]}`), torch một luồng, như giao thức chính. Xung CPU khóa bằng
  `lock_env.sh` nếu cpufreq ghi được; nếu không (thường gặp trên máy ảo) chỉ ghi lại và để A/A đo sàn nhiễu.
- Biến glibc như E10-C (`MALLOC_MMAP_THRESHOLD_=33554432`, `MALLOC_TRIM_THRESHOLD_=68719476736`) cho mọi thí nghiệm.
- Đo thời gian: `torch.cuda.synchronize()` ngay trước t0 và trước t1 của mọi phép đo, và trước mỗi mốc lồng (sau forward, decode, lọc τ, NMS).
  Tức là đo độ trễ của một khung xử lý đồng bộ (batch 1), đúng tình huống thời gian thực; chi phí đồng bộ nằm trong số đo, như nhau giữa các nhánh.
- Benchmark tham chiếu GPU (matmul 2048, 10 lần, trung vị 15) ở đầu mỗi khối cùng tham chiếu CPU; cờ trôi |Δ| > 3% như giao thức chính.

## Thí nghiệm (thứ tự cố định, `studies/gpu/run_gpu.sh`)
1. **A/A** 320 và 640 px (`studies/gpu/aa_gpu.py`, chép E5: 100 ảnh, 10 lần, khối 10): sàn nhiễu và MDE trên GPU.
2. **E9G** (`studies/gpu/e9_gpu.py`): tiêm ứng viên vào toàn pipeline YOLOv8n, lưới E9-R (320 px: 0, 10, 30, 50, 100, 300, 1000, 2100;
   640 px: 0, 10, 30, 50, 100, 300, 1000, 3000, 8400), ba hình học, có/không cap 300, bốn backend, 20 ảnh.
3. **E10G** (`studies/gpu/e10_gpu.py`): E10-C trên GPU (YOLOv5s 640 px, 50 ảnh × 5 seed × 2 phương pháp + 2 nhánh sạch, 3 + 20 lần, glibc cố định).
Mã runner là bản chép có ghi nguồn và SHA-256 của runner CPU (không sửa file cũ); khác biệt: thiết bị, đồng bộ, `UltraDev` (bản sao
`Ultra` với tensor tạo trên cùng thiết bị), seed thứ tự mới. Lược đồ raw giữ nguyên để dùng lại script phân tích.

## Trình tự
Thuê máy → cài venv, giải nén và kiểm đầu vào → smoke `lock_gpu.py` (status, lock auto, verify, unlock; so trạng thái) → chốt mục CHỜ CHỐT,
đổi tên PREREG, commit, tag → smoke runner `RUN_ID=smoke` (kiểm kỹ thuật: thoát 0, đủ DONE, cổng qua, `device_info` trong bản ghi pin là GPU;
KHÔNG đọc số đo) → phiên chính `RUN_ID=full-01` → sao về kèm SHA-256 hai phía → mở khóa GPU → mới trả máy.
Ước lượng thời gian (CHỜ CHỐT sau smoke): A/A vài phút mỗi canvas, E9G và E10G mỗi cái dưới 1-2 giờ trên GPU tầm T4.

## Endpoint
- **Chính:** (1) tỷ phần NMS trong một khung sạch của E10G (trung bình theo ảnh của nms_in/total ở nhánh sạch, KTC 95% bootstrap theo ảnh),
  từng backend; (2) Δt_total của tấn công E10G (ms, KTC 95% hai tầng) từng ô, so với ngưỡng gây hại 1,667 ms (chính) / 3,333 ms (độ nhạy)
  và với MDE trong phiên; tỷ số toàn trình từng ô.
- **Phụ:** forward/NMS/toàn trình sạch (trung vị); N*₀, N*₁₀, N_harm của E9G; tỷ số E9G ở N lớn nhất so với N = 0 (rời nhau, không cap);
  so với cùng đại lượng trên CPU đơn lõi và 5 lõi (mô tả, không kiểm định gộp); phân rã Δt (NMS trong pipeline, NMS vi mô, forward, phần còn lại).
- Quy tắc Amdahl của `e10_reference/analyze.py` dùng đường cong NMS của E1 trên CPU: KHÔNG là endpoint trên GPU, chỉ báo mô tả.

## Dự đoán (không mù)
- P1: forward sạch YOLOv5s 640 px trên GPU ngắn hơn CPU đơn lõi ít nhất 10 lần (< 26,5 ms).
- P2: tỷ phần NMS sạch của E10G lớn hơn CPU đơn lõi (0,05-0,20%) ở cả ba backend.
- P3: tỷ số E9G ở 2100 ứng viên rời nhau, không cap, 320 px, với NMS vòng lặp lớn hơn CPU đơn lõi (6,53).
- Không đặt dự đoán có hướng cho Δt_total của E10G so với 1,667 ms (NMS thư viện cũng được tăng tốc): báo đúng như đo.

## Phân tích (commit trước tag)
`bash sponge-sim/studies/gpu/analyze_gpu.sh <thư mục RUN_ID> <thư mục analysis>`: `e5_protocol/analyze.py` (A/A), `e9_pipeline/analyze.py --part a`
(MDE từ A/A của chính phiên), `n_harm_e9r.py` (N_harm), `e10_reference/analyze.py`, `e10r_reference_rerun/analyze_new.py` (lớp bọc Spearman
nếu page fault hằng số), rồi `studies/gpu/gpu_summary.py`. Ngưỡng N* đọc từ `e9g_part_a.json` theo đúng định nghĩa của Bảng N* trong bài.

## Ngoài phạm vi
INT8/TensorRT, batch > 1, nhiều GPU, NMS-free (YOLO26), thiết bị biên (Jetson): cần PREREG riêng.

## Đầu ra
`runs/gpu/<smoke|full-01>/<thí nghiệm>/` trên máy thuê; sao về `sponge-sim/results/gpu_<ngày>/` kèm SHA-256 hai phía trước khi trả máy.
Sai lệch: `prereg/DEVIATIONS_GPU_<ngày>.md` (chỉ thêm mục).

## Đã kiểm trước khi có máy (04/12, laptop)
- `py_compile` mọi file `studies/gpu/*.py`, `bash -n` mọi script: qua.
- `lock_gpu.py` với `nvidia-smi` giả: status, lock (`-pm 1`, `-lgc`, `-lmc`), từ chối khóa lần hai, unlock (`-rgc`, `-rmc`, trả `-pm 0`),
  chuyển tên trường `clocks_throttle_reasons` → `clocks_event_reasons`: đúng. `verify` (cần torch + GPU) CHƯA chạy.
- `gpu_summary.py` trên dữ liệu đơn lõi 04/12 sắp theo bố cục GPU: chạy hết, cho lại đúng số mức 1 lõi.
- CHƯA chạy: `aa_gpu.py`, `e9_gpu.py`, `e10_gpu.py`, `UltraDev`, `run_gpu.sh` (không có GPU; máy AMD đã tắt nên chưa thử được với
  `SPONGE_DEVICE=cpu`). Việc đầu tiên trên máy thuê: chạy ba runner với `--smoke` và `SPONGE_DEVICE=cpu` rồi `cuda` (ngoài tag, không đọc số).
