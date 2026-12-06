"""Benchmark downloaded NH753B archives locally. Pass the directory containing the ZIPs."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))


def main():
    folder = Path(sys.argv[1])
    with TemporaryDirectory() as scratch:
        os.environ.update(MARG_MODE='local', MARG_DATA_DIR=scratch, MARG_ENABLE_OCR='0')
        from marg.extraction import extract
        archives = [folder / name for name in sys.argv[2:]] or sorted(folder.glob('*.zip'))
        for archive in archives:
            with ZipFile(archive) as z:
                for member in z.infolist():
                    if member.is_dir() or Path(member.filename).suffix.lower() not in {'.pdf','.xlsx','.pptx'}:
                        continue
                    if member.file_size > 24 * 1024**2:
                        print(json.dumps(dict(file=member.filename, status='exceeds upload limit')), flush=True)
                        continue
                    start = perf_counter()
                    name = Path(member.filename).name
                    source = extract(name,z.read(member),'report','benchmark')[0]
                    intervals = [r for r in source['records'] if r.get('section_role') == 'cross_section_interval']
                    print(json.dumps(dict(file=name,status=source['status'],pages=source.get('coverage',{}).get('inspected'),
                        records=len(source['records']),intervals=len(intervals),seconds=round(perf_counter()-start,2))),flush=True)


if __name__ == '__main__':
    main()
