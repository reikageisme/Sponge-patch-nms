# Sổ tay 01/12/2026: làm tiếp trên laptop Ubuntu cho tới khi hoàn thiện bài

Đọc file này ĐẦU TIÊN khi mở phiên Claude Code mới trên laptop. Câu mở phiên gợi ý (copy-dán):

> Đọc docs/HANDOFF_20261201_LAPTOP_UBUNTU.md trên nhánh amd-replication-20261124, làm từ việc đầu tiên còn chưa đánh dấu ở mục 3, tuân thủ mục 2. Báo cáo theo khuôn 4 mục.

## 1. Hiện trạng (01/12/2026, máy Windows = máy đo AMD)
- Nhánh `amd-replication-20261124`. Trên GitHub tới `0de5370` (dữ liệu đo 28/11). Ở máy Windows có thêm các commit 01/12:
  `8aa4b4e` (viết lại bài theo đợt đo 28/11, Bảng 6/9/10/12, Hình 1/4/9), `88d7c02`, `78f1a8b` (sửa chú giải hình), và commit chứa file này.
  Muốn laptop có các commit đó: hoặc đẩy lên GitHub (cần người dùng đồng ý), hoặc dùng gói `transfer/amd-replication-20261201.bundle` (mục 4, việc T1).
- Kết quả đo 28/11 và cách đọc: `docs/reports/AMD_REVISION_RESULTS_20261201.md`. Tình trạng 6 góp ý của thầy: bảng ở mục 5.
- Máy Windows có các gói chép sang máy khác (thư mục `D:\Sponge-patch-study\transfer\`, KHÔNG có trên GitHub):

| File | Dùng cho | sha256 |
|---|---|---|
| `inputs_confirm_20261201.tar` (315 MB) | đầu vào phiên xác nhận E10-C + E12-M trên máy đo | `5c71b82a193f67ad2e797171aad0c0c1308ef7197f6b65f82c2ad3056e6a433a` |
| `e7_runs_20261201.tar` (146 MB) | sinh lại bảng của bài (bảng tab_spec đọc checkpoint E7) | `db20de0ad6e161472014bc8314e47bfb2ae6fd29e7a396ba0ab4682ddcb87476` |
| `amd-replication-20261201.bundle` | đưa các commit chưa push sang laptop | xem `transfer/amd-replication-20261201.bundle.sha256` |
| `inputs_revision_20261128.tar` | đầu vào đợt 28/11 (đã dùng) | `af37f48d36ad24a65536c089f09f2aa13f2da89295aaa39d34bdf842f5b20d6d` |

## 2. Quy tắc bắt buộc (tóm tắt CLAUDE.md của repo gốc, không có trên nhánh này)
1. Không xóa, di chuyển, ghi đè dữ liệu thô hay kết quả đã chạy (`outputs/**`, `sponge-sim/results/**`).
2. Không sửa code cũ (`core/`, `attack/`, `experiments/`, runner cũ trong `sponge-sim/studies/`); cần thì chép sang file mới, ghi nguồn + SHA256.
3. Mọi con số trong bài phải truy được tới raw. Bảng và số trong chữ sinh bằng `paper_en/tables_q3/make_tables_en.py`, kiểm bằng
   `check_numbers_en.py`. Không làm tròn cho đẹp, không điền số khi chưa có nguồn. Kết quả âm giữ nguyên.
4. PREREG + `git tag` TRƯỚC khi đo; Claude DỪNG hỏi người dùng trước mỗi tag PREREG. Sai lệch ghi DEVIATIONS.
5. Claude không cài gói hệ thống, không đổi cấu hình máy: in lệnh cho người dùng tự gõ (apt, mount, timer, khóa xung trên máy đo).
6. Trong lúc đo, chỉ tiến trình đo được chạy trên máy đo; không SSH vào đọc log, không poll; kiểm `ALL_DONE` bằng MỘT lệnh sau thời gian ước tính.
7. Chỉ `git add` đúng file của việc đang làm; không reset/clean/force-push. Đẩy lên GitHub và tạo tag chỉ khi người dùng đồng ý.
8. Mọi phép đo thời gian của bài chỉ trên máy AMD khóa xung (Xubuntu live). Laptop KHÔNG dùng để đo số đưa vào bài.

## 3. Danh sách việc (đánh dấu [x] khi xong, ghi commit)
- [ ] **T1. Đưa bản mới nhất sang laptop** (mục 4).
- [ ] **T2. Biên dịch bài trên laptop và kiểm bằng mắt** (mục 6): Hình 1, 4, 9 nằm đúng chỗ, Bảng 1/4/5/6 không lệch cột trong bản trích văn bản,
      không còn tham chiếu `??`, caption không quá 60 từ.
- [x] **T3. Tài liệu tham khảo còn thiếu** (mục 7): Gontara 2026, survey 09/2026, Daedalus, Beyond PhantomSponges, Chen ACCV 2024, TrackFlood, YOLO26;
      viết đoạn tách điểm mới và thêm hàng vào Bảng 1. Xong 03-04/12 (84aa4fb; Chen ACCV 2024 và YOLO26 ngày 04/12). Chen ACCV 2024 lấy từ trang
      tóm tắt và BibTeX của CVF (PDF không đọc được trong phiên này); bài đó đã chỉ ra page fault là nguyên nhân gốc của lỗ hổng trễ, nên đóng góp
      (d) được viết lại: điểm mới chỉ là vai trò của page fault như sai lệch giữa nhánh sạch và nhánh tấn công. Nên đọc PDF để kiểm lại câu này.
- [x] **T4. Chốt PREREG phiên xác nhận** `sponge-sim/prereg/DRAFT_PREREG_AMD_CONFIRM_20261201.md` (mục "CHỜ CHỐT"), đổi tên, commit, tag (người dùng duyệt).
      Xong 03/12: tag `prereg-amd-confirm-20261203` (c488ece).
- [x] **T4b. Sửa ổ live 128 GB và SSH** (mục 7b) — trước T5. Xong 03/12 (DEVIATIONS_AMD_CONFIRM_20261203 mục 1).
- [x] **T5. Chạy phiên xác nhận E10-C + E12-M trên máy đo** (mục 8), mang kết quả về, kiểm SHA hai phía.
      Xong 03-04/12: `sponge-sim/results/amd_confirm_20261203/` (41/41 file khớp SHA hai phía; CPU 2 đã mở khóa sau khi kiểm).
- [x] **T6. Phân tích phiên xác nhận và cập nhật bài** (mục 9): thay E10-RM bằng E10-C nếu xác nhận; nếu không, bỏ con số 8–11,6 ms khỏi tóm tắt/kết luận.
      Xong 04/12: E10-C xác nhận (5/5 dự đoán đạt; 7,06–10,0 ms, cận dưới ≥ 4,54 ms ở 6/6 ô); bài, Bảng 9/10/12, Hình 9 đã đổi sang E10-C.
      E12-M: kết luận E12 giữ nguyên; dự đoán mức chậm 640 px trượt với tv_nms theo cách tính đã đăng ký (giải thích post hoc trong bài).
- [ ] **T7. Quyết định phụ lục Raspberry Pi** (giữ rút gọn hay bỏ) và sửa theo quyết định.
- [x] **T8. CPU đa luồng** (mục 10): viết PREREG riêng, sửa công cụ khóa nhiều lõi, đo trên máy AMD.
- [x] **T8 (tiến độ 03/12):** runner `studies/linux_profile/run_multicore.sh` và `studies/multicore/e9_reduced.py` đã viết (ad8779c), PREREG còn nháp, chưa smoke `lock_env_multi.py`.
- [x] **T8 (xong 04/12):** PREREG `PREREG_AMD_MULTICORE_20261204.md`, tag `prereg-amd-multicore-20261204` (d383a6a); smoke 4 mức qua; phiên chính `full-01` 1/2/4/5 lõi 23:57-04:36 UTC, rc=0 mọi mức; sao về `sponge-sim/results/amd_multicore_20261204/` (309 file, SHA hai phía khớp); phân tích `analyze_levels.sh`; bài: mục Thread scaling + Bảng `tab:threads`, tóm tắt, đóng góp (v), thảo luận, giới hạn, kết luận, dòng `tab:dev`. Cả ba dự đoán đúng (forward 265 → 94 ms, Δt_NMS 7,4-11,0 ms không đổi, tăng tương đối 3,0-4,1% → 7,5-10,8%). Bản chốt PREREG do Claude chốt theo chỉ thị; tác giả đã duyệt 04/12 (sau khi có kết quả).
- [ ] **T9. GPU — 05/12: không làm do không có kinh phí thuê máy; ghi là giới hạn (bài đã ghi ở Threats/Kết luận), giữ PREREG nháp và mã cho lần sau. Trả lời thầy: `docs/TRA_LOI_GOP_Y_THAY_20261205.md`.** (mục 10): chọn máy, PREREG riêng. Ghi chú 04/12: GPU của máy AMD là GeForce GTX 560 Ti (GF114, Fermi, `lspci`), CUDA/PyTorch hiện hành không hỗ trợ, nên cần máy khác.
- [ ] **T9 (04/12):** bản nháp `sponge-sim/prereg/DRAFT_PREREG_GPU_20261204.md` + `sponge-sim/studies/gpu/` (lock_gpu.py, gpu_common.py, aa_gpu.py, e9_gpu.py, e10_gpu.py, run_gpu.sh, analyze_gpu.sh, gpu_summary.py). Cần: tác giả thuê máy GPU (Volta trở lên, root, máy ảo nguyên GPU), mang `inputs_confirm_20261201.tar`; smoke công cụ khóa, chốt xung, đổi tên PREREG, tag, rồi đo.
- [ ] **T10. Hoàn thiện**: chạy `make_tables_en.py`, `check_numbers_en.py`, `check_manuscript.py`, `make_bundle.py`, biên dịch, gửi thầy kèm danh sách "đã sửa theo từng góp ý".
      Tiến độ 04/12: bảng dựng lại và `check_numbers_en.py` khớp (qua lớp bọc vì `t_spec` cần checkpoint E7 không có ở máy này, xem
      DEVIATIONS_AMD_CONFIRM mục 13); `check_manuscript.py` sạch; pdflatex trong WSL ra 22 trang, không lỗi, không tham chiếu thiếu.
      Còn: `make_bundle.py`, gửi thầy.

## 4. T1: đưa bản mới nhất sang laptop
Cách A (khi người dùng đã đồng ý push từ máy Windows): trên laptop
```bash
git clone -b amd-replication-20261124 https://github.com/reikageisme/Sponge-patch-nms.git sponge && cd sponge
```
Cách B (không push): chép `transfer/amd-replication-20261201.bundle` sang laptop (USB), rồi
```bash
git clone -b amd-replication-20261124 https://github.com/reikageisme/Sponge-patch-nms.git sponge && cd sponge
sha256sum ../amd-replication-20261201.bundle      # so với file .sha256 đi kèm
git fetch ../amd-replication-20261201.bundle amd-replication-20261124:refs/remotes/bundle/amd
git merge --ff-only bundle/amd                    # phải là fast-forward; nếu không, dừng và hỏi
```
Để sinh lại bảng trên laptop cần thêm hai thứ không có trên GitHub: chép `e7_runs_20261201.tar` rồi `tar -xf e7_runs_20261201.tar` ở gốc repo,
và kiểm có `paper/vi/tables/make_tables.py` (đã commit vào nhánh từ 01/12; nếu thiếu, chép từ repo gốc trên ổ D:).

## 5. Tình trạng 6 góp ý của thầy (01/12)
| # | Góp ý | Tình trạng | Còn thiếu |
|---|---|---|---|
| 1 | YOLOv5s nhiễu 2,8%; Bảng 10 lệch | Đã đo lại (E10-R): nguyên nhân là page fault ở nhánh sạch (bộ cấp phát glibc); NMS trong pipeline = NMS vi mô | Hiệu ứng tấn công 8–11,6 ms mới từ phiên thăm dò 10 ảnh → **T4–T6** |
| 2 | Gontara 2026, survey 09/2026 | Chưa; đã bỏ câu "chưa ai làm" | **T3** (cần nguồn, laptop có mạng) |
| 3 | Bỏ đóng góp (i), đưa hình học/số lớp lên | Xong | — |
| 4 | Lưới N* 10/30/50 | Đã đo (E9-R); N* so với N=0 vẫn ở 10 (bước gọi NMS khác rỗng); N* so với N=10 (post hoc) 30 / 100–1000 | Ghi rõ post hoc; có thể đăng ký trước N*₁₀ ở lần đo sau |
| 5 | Ngưỡng gây hại | Xong (1,667 ms, đăng ký trước) | — |
| 6 | Một lõi; Pi ngược chiều; đa luồng + GPU | Đa luồng xong 04/12 (T8); GPU không đo được trên máy AMD (Fermi), ghi giới hạn | **T7–T9** |
Việc cũ còn lại: Bảng 1/4/5/6 đã sửa nguồn nhưng chưa kiểm trong PDF (**T2**); tài liệu Daedalus, Beyond PhantomSponges, Chen ACCV 2024, TrackFlood, YOLO26 (**T3**).

## 6. T2: biên dịch trên laptop Ubuntu (người dùng tự cài gói)
```bash
sudo apt install -y texlive-xetex texlive-latex-extra texlive-science texlive-fonts-extra texlive-bibtex-extra latexmk poppler-utils fonts-stix
python3 -X utf8 paper_en/make_bundle.py EN_<yyyy-mm-dd>_<mo-ta>   # tạo paper_en/cac_ban/EN_.../ (thư mục tự đủ, không zip)
cd paper_en/cac_ban/EN_<yyyy-mm-dd>_<mo-ta>
xelatex -interaction=nonstopmode main && bibtex main && xelatex -interaction=nonstopmode main && xelatex -interaction=nonstopmode main
grep -n "undefined\|Overfull \\\\hbox" main.log | head -40
pdftotext -layout main.pdf - | less                 # tìm "Table 1", "Table 4", "Table 5", "Table 6": mỗi dòng đủ cột, nhãn lặp ở từng dòng
```
Mở `main.pdf`, xem trang có Hình 1 (pipeline), Hình 4 (ngưỡng), Hình 9 (tấn công toàn ảnh): chữ trong hình đọc được, hình rộng đúng khổ chữ.
Hình được vẽ bằng `sponge-sim/studies/figures/make_figs_revision.py` (SVG → PDF qua Microsoft Edge trên Windows). Trên Ubuntu muốn vẽ lại:
thay hàm `export` bằng in qua Chromium (`chromium --headless --print-to-pdf=...`) hoặc chạy trên máy Windows; số đã vẽ nằm trong `figures/*_data.json`.

## 7. T3: tài liệu tham khảo
Laptop có mạng: người dùng cho phép tìm web hoặc gửi PDF/BibTeX. Với mỗi bài: đọc bản gốc, ghi BibTeX đầy đủ (DOI/trang hội nghị) vào
`paper_en/references.bib`, KHÔNG viết từ trí nhớ. Chỗ cần thêm đã đánh dấu `% TODO(review 27/11)` ở Bảng 1 trong `main.tex`.
Viết đoạn "khác gì" theo từng trục: nếu Gontara 2026 đã làm replay ứng viên, quét top-K, đo theo công đoạn thì ghi thẳng là đã có; điểm của bài này:
sàn nhiễu A/A trên lõi khóa xung, ngưỡng gây hại, phân bố lớp với `batched_nms`, phát hiện sai lệch do bộ cấp phát, patch thật đo end-to-end + TOST.
Survey 09/2026 có công thức trễ hạn kiểu Amdahl: trích nó tại mục 3.4 (mô hình ngân sách), giữ câu "không phải đóng góp lý thuyết".

## 7b. Ổ live mới 128 GB (ADATA SP900, 03/12/2026): làm TRƯỚC T5
Đọc ổ từ Windows (chỉ đọc) ngày 03/12: FAT32 30 GB (Rufus, Xubuntu 24.04.5) + khoảng 89 GB chưa phân vùng; chế độ "lưu thay đổi" là file
`/sponge-live/writable` 4 GB (giới hạn FAT32, đã dùng 3,09 GB, còn khoảng 1,2 GB). SSH trong lớp ghi đã chạy được tới 28/11, nhưng
`/etc/ssh/sshd_config` chỉ còn 1 dòng từ 24/11 (thiếu `Include` và `Subsystem sftp`, nên `scp` dễ hỏng). Nhật ký không có lần khởi động
nào sau 28/11, nên lỗi SSH ngày 03/12 chưa rõ: cần nguyên văn thông báo lỗi.
Cách sửa: script `sponge-sim/studies/linux_profile/fix_live_usb_128gb.sh` (bản sao trên USB: `/cdrom/sponge-fix/`). Khởi động mục
"Try or Install Xubuntu" (không lưu thay đổi), chạy `sudo bash /cdrom/sponge-fix/fix_live_usb_128gb.sh`: tạo phân vùng ext4 nhãn
`writable` trên phần trống, chép nguyên lớp ghi cũ sang và nới ra hết, khôi phục `sshd_config` mặc định của Ubuntu, đổi tên file 4 GB cũ
thành `writable.old-4gb` (không xóa). Sau đó khởi động mục mặc định và kiểm theo phần cuối script (df khoảng 85-89 GB, `sshd -t`, `scp`).
Khi đã có phân vùng lớn: ở mục 8 có thể giải nén đầu vào vào ổ thay vì `/dev/shm`; ghi lựa chọn vào DEVIATIONS của phiên đó.

## 8. T5: phiên xác nhận trên máy đo AMD (Xubuntu live; như sổ tay 28/11, kèm bài học)
Người dùng tự làm trên máy đo: tắt Windows bằng Shift + Shut down, khởi động USB live, mạng, `sudo apt install -y openssh-server`, `passwd`,
rồi TRƯỚC khi đo: `sudo systemctl stop apt-daily.timer apt-daily-upgrade.timer motd-news.timer man-db.timer fstrim.timer`
(28/11 timer apt làm đầy lớp ghi USB, hỏng một phiên). Không có tmux: chạy bằng `setsid nohup ... &`.
```bash
mkdir -p ~/ws && cd ~/ws
git clone --depth 1 --branch prereg-amd-confirm-<ngày> https://github.com/reikageisme/Sponge-patch-nms.git repo && cd repo
python3 -m venv .venv && .venv/bin/pip install --extra-index-url https://download.pytorch.org/whl/cpu -r sponge-sim/results/amd_20261124/full-01/e10/environment.txt
sudo mkdir -p /mnt/d && sudo mount -o ro /dev/<phân-vùng-Data> /mnt/d
mkdir -p /dev/shm/in && tar -xf /mnt/d/Sponge-patch-study/transfer/inputs_confirm_20261201.tar -C /dev/shm/in   # đầu vào trong RAM như 28/11
(cd /dev/shm/in && sha256sum -c --quiet INPUTS_SHA256.txt && echo INPUTS_OK)
ln -s /dev/shm/in/outputs outputs && ln -s /dev/shm/in/yolov8n.pt yolov8n.pt
mkdir -p sponge-sim/results/e7_gpu/final/runs && ln -s /dev/shm/in/sponge-sim/results/e7_gpu/final/runs/e7 sponge-sim/results/e7_gpu/final/runs/e7
sudo umount /mnt/d
sudo bash sponge-sim/studies/linux_profile/lock_env.sh lock 2 3600000 --global-boost --seconds 35
PREREG_TAG=prereg-amd-confirm-<ngày> RUN_ID=smoke setsid nohup bash sponge-sim/studies/linux_profile/run_confirm.sh smoke > runs_smoke.out 2>&1 &
```
Sau khoảng 30 phút, MỘT lệnh: `ls runs/amd-confirm/smoke/ALL_DONE; tail -3 runs_smoke.out`. Người dùng duyệt rồi chạy phiên chính
(`RUN_ID=full-01 ... run_confirm.sh full`, ước lượng 3,5–4 h + 1,2 h). Ghi mọi khác biệt so với PREREG vào `DEVIATIONS_AMD_CONFIRM_<ngày>.md` trước khi chạy tiếp.
Mang về: `find full-01 smoke -type f -print0 | sort -z | xargs -0 sha256sum > results.sha256`, `scp -r`, `sha256sum -c` ở laptop, rồi mới
`lock_env.sh unlock 2` và tắt máy. Lưu vào `sponge-sim/results/amd_confirm_<ngày>/` (thư mục mới).

## 9. T6: phân tích và cập nhật bài
```bash
R=sponge-sim/results/amd_confirm_<ngày>; E1=sponge-sim/results/amd_20261124/full-01/e1/run
python3 -X utf8 sponge-sim/studies/e10_reference/analyze.py $R/full-01/e10c/run $E1/summary.json $E1/raw_P1_cpu2.jsonl $R/analysis/e10c_summary.json
python3 -X utf8 sponge-sim/results/amd_revision_20261128/analysis/analyze_new_safe_spearman.py sponge-sim/studies/e10r_reference_rerun/analyze_new.py $R/full-01/e10c/run
python3 -X utf8 sponge-sim/studies/e12_patch_remeasure_gated/analyze.py $R/full-01/e12m/run $R/analysis/e12m
```
Rồi trong `paper_en/tables_q3/make_tables_en.py`: thêm nguồn E10-C vào `RUNS10` (đặt E10-C là phiên chính, E10-RM thành thăm dò), chạy lại
`make_tables_en.py` và `check_numbers_en.py`; sửa chữ ở tóm tắt, RQ3, thảo luận 5.3, hạn chế, kết luận (các chỗ có chữ "exploratory");
trỏ `fig_e10` trong `make_figs_revision.py` sang E10-C rồi vẽ lại Hình 9.

## 10. T8, T9: thiết kế đề xuất (chưa đăng ký)
- **CPU đa luồng:** 1, 2, 4, 6 luồng, mỗi luồng một lõi vật lý, mọi SMT anh em offline, cùng 3,6 GHz. `lock_env.sh` hiện chỉ khóa MỘT CPU:
  cần bản sao mới khóa danh sách CPU (không sửa bản cũ). Runner dùng `torch.set_num_threads(len(cpus))` theo `SPONGE_PROFILES`
  (ví dụ `{"P4":[2,3,4,5]}`). Đo A/A từng mức luồng + E9-R (rời nhau/trộn) + E10-C rút gọn. Dự đoán theo H4: forward nhanh lên, NMS
  chạy tuần tự, tỷ phần NMS và tỷ số toàn trình tăng theo số luồng.
- **GPU:** `timing.timed(..., sync=torch.cuda.synchronize)` đã hỗ trợ; khóa xung GPU do người dùng tự đặt; đo NMS trên GPU và NMS trên CPU sau
  forward GPU. Cần biết máy nào.
- **Pi:** đề xuất giữ rút gọn, đổi tên mục thành "chế độ hậu xử lý chiếm ưu thế (YOLOv8n-seg)", nói rõ chiều kết quả khớp H4, không quy cơ chế cho NMS.

## 11. Lưu ý kỹ thuật
- Trên Windows (autocrlf), file trong `sponge-sim/results/amd_revision_20261128/` được checkout với CRLF nên `sha256sum -c` báo sai;
  bản trong git là LF và khớp (đã kiểm 73/73 trên blob). Trên Ubuntu không gặp vấn đề này.
- Từ 05/12: mỗi bản bài là một thư mục trong `paper_en/cac_ban/` (xem `paper_en/cac_ban/README.md`); bản tiếng Việt đóng băng ở
  `paper_en/cac_ban/VI_2026-11-24_ban-tieng-viet-cu/` (không đồng bộ với bản tiếng Anh); file nguồn cũ `mainvi.tex`, `TODO.md` nằm trong `paper_en/_luu_tru/`.
