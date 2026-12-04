#!/usr/bin/env python3
"""Build installable Kodi add-on ZIP with correct root folder."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import hashlib

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / 'plugin.video.konystream'


def main():
    info = ET.parse(ADDON / 'addon.xml').getroot()
    name = '%s-%s.zip' % (info.attrib['id'], info.attrib['version'])
    out = ROOT / name
    with ZipFile(out, 'w', ZIP_DEFLATED) as z:
        for p in ADDON.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc'):
                z.write(p, ADDON.name + '/' + p.relative_to(ADDON).as_posix())
    with ZipFile(out) as z:
        bad = z.testzip()
        assert bad is None, bad
        assert '%s/addon.xml' % ADDON.name in z.namelist()
    checksum = hashlib.sha256(out.read_bytes()).hexdigest()
    print('[OK] Kodi ZIP:', out)
    print('[OK] SHA256:', checksum)
    return out

if __name__ == '__main__':
    main()
