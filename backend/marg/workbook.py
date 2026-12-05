"""Read OOXML cells without executing workbook logic or loading external links."""
from pathlib import PurePosixPath
from defusedxml.ElementTree import fromstring

MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PKG = '{http://schemas.openxmlformats.org/package/2006/relationships}'


def read_workbook(entries):
    files = dict(entries)
    workbook = fromstring(files['xl/workbook.xml'])
    metadata = fromstring(files['xl/_rels/workbook.xml.rels'])
    relationships = {item.attrib['Id']: item.attrib['Target']
                     for item in metadata.findall(f'{PKG}Relationship') if item.get('TargetMode') != 'External'}
    shared = []
    if 'xl/sharedStrings.xml' in files:
        shared = [''.join(t.text or '' for t in element.iter(f'{MAIN}t'))
                  for element in fromstring(files['xl/sharedStrings.xml']).iter(f'{MAIN}si')]
    for sheet in workbook.iter(f'{MAIN}sheet'):
        target = relationships.get(sheet.get(f'{REL}id'))
        if not target:
            continue
        path = target.lstrip('/') if target.startswith('/') else str(PurePosixPath('xl', target))
        if path not in files or not path.startswith('xl/worksheets/'):
            continue
        root = fromstring(files[path])
        yield sheet.get('name', path), sheet.get('state', 'visible'), root, shared


def sheet_rows(root, shared):
    for index, row in enumerate(root.iter(f'{MAIN}row'), 1):
        values = []
        for i, cell in enumerate(row.findall(f'{MAIN}c'), 1):
            location = cell.get('r', f'R{index}C{i}')
            column = ''.join(letter for letter in location if letter.isalpha())
            cache = cell.findtext(f'{MAIN}v')
            formula = cell.findtext(f'{MAIN}f')
            if cell.get('t') == 'inlineStr':
                cache = ''.join(t.text or '' for t in cell.iter(f'{MAIN}t'))
            elif cell.get('t') == 's' and cache is not None:
                cache = shared[int(cache)]
            elif cell.get('t') == 'e':
                cache = None
            values.append((column, location, cache, formula))
        yield row.get('r', str(index)), values
