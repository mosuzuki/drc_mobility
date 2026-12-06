#!/usr/bin/env python3
"""Stage browser dependencies; retain source PDFs and audit data in the repo."""
from pathlib import Path
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]

def build(destination=None):
    target = Path(destination) if destination else ROOT / '_site'
    if target.exists() and any(target.iterdir()):
        if target.resolve() != (ROOT / '_site').resolve():
            raise ValueError('Custom build destination must be empty')
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'index.html', target / 'index.html')
    shutil.copytree(ROOT / 'assets', target / 'assets', dirs_exist_ok=True)
    app_source = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
    config = app_source.split('};', 1)[0]
    sources = sorted(set(re.findall(r"['\"](data/[^'\"]+)['\"]", config)))
    if not sources:
        raise ValueError('No public data dependencies found')
    revisions = {}
    for relative in sources:
        source = ROOT / relative
        if not source.is_file():
            raise FileNotFoundError(relative)
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        revisions[relative] = hashlib.sha256(dest.read_bytes()).hexdigest()[:16]
    # A Pages deployment may coexist with old browser caches for several minutes.
    # Content versions ensure the new app requests the exact current data files.
    app = f'const DATA_REVISIONS = Object.freeze({json.dumps(revisions)});\n' + app_source
    rev = hashlib.sha256(app.encode('utf-8')).hexdigest()[:16]
    (target / 'assets/app.js').write_text(app, encoding='utf-8')
    index = target / 'index.html'
    html = index.read_text(encoding='utf-8')
    html, count = re.subn(r'src="assets/app\.js(?:\?[^"]*)?"', f'src="assets/app.js?v={rev}"', html)
    if count != 1:
        raise ValueError('Expected one dashboard application script')
    index.write_text(html, encoding='utf-8')
    (target / '.nojekyll').touch()
    print(f'Public site: {len(sources)} data files; {target}')
    return target

if __name__ == '__main__':
    build()
