"""POST HOC (viết 04/12/2026 SAU khi thấy confirm_levels.json của phiên xác nhận). Mô tả, không phải endpoint đăng ký trước.
Câu hỏi: điểm cắt 2-means theo từng backend (cách tính của revision_posthoc.py:levels) có đang chia một phân phối một đỉnh không?
In chi tiết two_means + cờ bimodal của diag_posthoc cho nhánh sạch 640 px từng backend, và tỷ lệ mức chậm theo nhánh khi dùng điểm
cắt chung (từ mọi nhánh sạch), cho cả E12 ngày 24/11 và E12-M ngày 03/12.

    python -X utf8 sponge-sim/studies/amd_confirm/posthoc_levels_detail.py <raw E12 24/11> <raw E12-M> <json ra>
"""
import importlib.util, json, sys, statistics
from collections import defaultdict
from pathlib import Path
SIM = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location('diag', SIM / 'studies' / 'review_20261127' / 'diag_posthoc.py')
diag = importlib.util.module_from_spec(_s); _s.loader.exec_module(diag)

def load(p):
    rows = []
    with open(p, encoding='utf-8') as f:
        for line in f:
            if '"pipeline"' in line:
                r = json.loads(line)
                if r.get('kind') == 'pipeline' and r['canvas'] == 640:
                    rows.append((r['backend'], r['arm'], r['total_ns'] / 1e6))
    return rows

def detail(rows):
    out = {}
    allclean = [t for b, a, t in rows if a.startswith('clean')]
    tm = diag.two_means(allclean); out['pooled_clean'] = dict(split=tm, bimodal=diag.bimodal(tm))
    for be in sorted({b for b, _, _ in rows}):
        c = [t for b, a, t in rows if b == be and a.startswith('clean')]
        t2 = diag.two_means(c)
        d = dict(split=t2, bimodal=diag.bimodal(t2), clean_median=statistics.median(c))
        for name, cut in (('own_cut', t2['cut_ms']), ('pooled_cut', tm['cut_ms'])):
            by = defaultdict(list)
            for b, a, t in rows:
                if b == be: by[a].append(t > cut)
            d['share_slow_' + name] = {a: round(sum(v) / len(v), 4) for a, v in sorted(by.items())}
        out[be] = d
    return out

res = {'note': 'post hoc, mô tả', 'e12_20261124': detail(load(sys.argv[1])), 'e12m_20261203': detail(load(sys.argv[2]))}
Path(sys.argv[3]).write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps(res, indent=1))
