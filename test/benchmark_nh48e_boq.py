"""Score NH48E printed BOQ arithmetic by bill row using the bundled independent answer key."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def main():
    import openpyxl
    folder = ROOT / 'docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large'
    workbook = openpyxl.load_workbook(next(folder.glob('Ground_Truth*.xlsx')), read_only=True, data_only=True)
    try:
        expected = {re.search(r'\bR\d+\b', row[3])[0] for row in list(workbook['Defects'].values)[1:]
                    if row[3].startswith('Arithmetic error:')}
    finally:
        workbook.close()
    with TemporaryDirectory() as data_dir:
        os.environ.update(MARG_DATA_DIR=data_dir, MARG_MODE='local', MARG_ENABLE_OCR='0')
        from marg.extraction import extract
        from marg.api import NewProject, new_project
        from marg.validation import revision
        source_file = folder / 'Sample_DPR_NH48E_Master.pdf'
        project = new_project(NewProject(name='NH48E benchmark'), 'reviewer')
        start = perf_counter()
        source, = extract(source_file.name, source_file.read_bytes(), 'report', project['id'])
        project['sources'] = [source]
        project['active'] = [source['id']]
        revision(project, project['active'])
        checks = [c for c in project['checks'] if c['rule'] == 'B01']
        flagged = {re.search(r'/ (R\d+) /', c['inputs'][0]['locator'])[1] for c in checks if c['outcome']=='fail'}
        print(json.dumps(dict(seconds=round(perf_counter()-start,2), pages=source['coverage']['inspected'],
            checks=dict(Counter(c['rule'] for c in project['checks'])), arithmetic_outcomes=dict(Counter(c['outcome'] for c in checks)),
            expected=sorted(expected), matched=sorted(expected & flagged), missed=sorted(expected-flagged),
            extra_count=len(flagged-expected), extra_examples=sorted(flagged-expected)[:10]), indent=2))


if __name__ == '__main__':
    main()
