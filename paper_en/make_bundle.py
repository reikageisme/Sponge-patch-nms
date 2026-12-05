"""Xuất một BẢN của bài tiếng Anh thành một thư mục tự đủ (không zip), đặt trong paper_en/cac_ban/<TEN_BAN>/.

    python -X utf8 paper_en/make_bundle.py EN_<yyyy-mm-dd>_<mo-ta-ngan>

Thư mục chỉ chứa main.tex và đúng các file nó dùng (bảng, hình, lớp cas-dc, bib, bst). Mở trên Overleaf: New Project > Upload Project,
chọn các file trong thư mục (hoặc nén thư mục này lúc cần upload); trình biên dịch XeLaTeX, biên dịch hai lần. Không ghi đè một bản đã có.
Bản cũ (16-17/11/2026) dựng một gói chung cho main.tex + mainvi.tex và nén zip; từ 05/12/2026 mỗi bản là một thư mục riêng.
"""
import re
import shutil
import sys
from datetime import date
from pathlib import Path

R = Path(__file__).resolve().parent
if len(sys.argv) != 2 or not re.fullmatch(r'[A-Z]{2}_\d{4}-\d{2}-\d{2}_[A-Za-z0-9-]+', sys.argv[1]):
    raise SystemExit('dùng: make_bundle.py EN_<yyyy-mm-dd>_<mo-ta-ngan>   (ví dụ EN_2026-12-05_ban-day-du-thieu-GPU)')
dest = R / 'cac_ban' / sys.argv[1]
if dest.exists():
    raise SystemExit(f'{dest} đã có: không ghi đè một bản đã xuất')
files = ['main.tex', 'references.bib', 'apa7num.bst', 'cas-dc.cls', 'cas-common.sty', 'thumbnails/cas-email.jpeg']
body = (R / 'main.tex').read_text(encoding='utf-8').split(chr(92) + 'begin{document}')[1]
used = {m + '.tex' for m in re.findall(r'\\input\{([^}]+)\}', body)}
used |= {'figures/' + m for m in re.findall(r'\\includegraphics\[[^\]]*\]\{([^}]+)\}', body)}
for f in files + sorted(used):
    assert (R / f).exists(), f
    (dest / f).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(R / f, dest / f)
(dest / 'BIEN_DICH.txt').write_text(
    f'Bản: {sys.argv[1]} (xuất {date.today().isoformat()} từ paper_en/main.tex)\n'
    'Overleaf: New Project > Upload Project, chọn toàn bộ file của thư mục này (giữ thư mục figures/ và tables_q3/).\n'
    'Trình biên dịch: XeLaTeX (Menu > Compiler). Biên dịch hai lần.\n'
    'Máy có TeX: xelatex main && bibtex main && xelatex main && xelatex main\n', encoding='utf-8', newline='\n')
print('bản:', dest.relative_to(R.parent), '| số file:', len(files) + len(used) + 1)
