"""Đóng gói đầu vào cho phiên xác nhận (E10-C, E12-M) để mang sang Xubuntu live. CHỈ ĐỌC dữ liệu nguồn.

    python -X utf8 <đường-dẫn>/pack_inputs_confirm.py D:/Sponge-patch-study D:/Sponge-patch-study/transfer/inputs_confirm_<ngày>.tar

Gồm mọi file của pack_inputs_revision.py (E10) cộng thêm cho E12: patches_index.json, manifest và các patch cuối
(patch_q62500*.npy) của E7, và bản ghi ảnh sạch X1-500 (evaluation/clean_seed0_q0.json). Đường dẫn trong tar tương đối so với
gốc repo, kèm INPUTS_SHA256.txt. Runner tự kiểm SHA-256 của patch (fail-closed); file này chỉ để kiểm việc chép.
"""
from __future__ import annotations

import importlib.util
import io
import sys
import tarfile
from pathlib import Path

_spec = importlib.util.spec_from_file_location('rev', Path(__file__).with_name('pack_inputs_revision.py'))
rev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rev)
E7 = 'sponge-sim/results/e7_gpu/final/runs/e7'


def files(root: Path) -> list[Path]:
    out = rev.files(root)
    e7 = root / E7
    out += [e7 / 'patches_index.json'] + [p for p in (e7 / 'manifest.json', e7 / 'manifest_trial_c2.json') if p.is_file()]
    out += sorted(e7.rglob('patch_q62500*.npy'))
    out.append(root / 'outputs/x1_500img_20261018/evaluation/clean_seed0_q0.json')
    return out


def main():
    root, dest = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise SystemExit(f'{dest} đã có, không ghi đè')
    fs = files(root)
    missing = [str(p) for p in fs if not p.is_file()]
    if missing:
        raise SystemExit('thiếu file: ' + ', '.join(missing[:10]))
    lines = []
    with tarfile.open(dest, 'w', format=tarfile.PAX_FORMAT) as tar:
        for p in fs:
            rel = p.relative_to(root).as_posix()
            tar.add(p, arcname=rel)
            lines.append(f'{rev.sha256(p)}  {rel}')
        info = tarfile.TarInfo('outputs/runtime/reference_config')
        info.type, info.mode = tarfile.DIRTYPE, 0o755
        tar.addfile(info)
        data = ('\n'.join(lines) + '\n').encode()
        info = tarfile.TarInfo('INPUTS_SHA256.txt')
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    n_patch = sum(1 for p in fs if p.suffix == '.npy' and 'e7' in p.parts)
    print(f'{len(fs)} files ({n_patch} E7 patches), {dest.stat().st_size / 1e6:.1f} MB -> {dest}')
    print(f'sha256 of tar: {rev.sha256(dest)}')


if __name__ == '__main__':
    main()
