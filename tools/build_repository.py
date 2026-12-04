#!/usr/bin/env python3
"""Generate GitHub Pages Kodi update repository and installable repository ZIP."""
import argparse
import hashlib
import shutil
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description='Build Kodi repository for GitHub Pages')
    ap.add_argument('--base-url', required=True, help='e.g. https://USER.github.io/kony-stream-kodi/')
    args = ap.parse_args()
    base = args.base_url.rstrip('/') + '/'
    if not base.startswith('https://') or 'USERNAME' in base or 'YOUR' in base:
        ap.error('Use a real https GitHub Pages base URL, not a placeholder')

    addon_folder = ROOT / 'plugin.video.konystream'
    addon = ET.parse(addon_folder / 'addon.xml').getroot()
    addon_id, version = addon.get('id'), addon.get('version')
    addon_zip = ROOT / ('%s-%s.zip' % (addon_id, version))
    if not addon_zip.exists():
        from build_release import main as build_release
        build_release()
    site = ROOT / 'site'
    site.mkdir(exist_ok=True)
    plugin_dest = site / addon_id
    plugin_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(addon_zip, plugin_dest / addon_zip.name)

    repo_id = 'repository.konystream'
    repo_name = '%s-1.0.0.zip' % repo_id
    repo_folder = ROOT / 'build' / repo_id
    repo_folder.mkdir(parents=True, exist_ok=True)
    repo = ET.Element('addon', id=repo_id, name='KONY STREAM Repository', version='1.0.0', **{'provider-name': 'KONY STREAM'})
    x = ET.SubElement(repo, 'extension', point='xbmc.addon.repository', name='KONY STREAM')
    d = ET.SubElement(x, 'dir')
    ET.SubElement(d, 'info', compressed='false').text = base + 'addons.xml'
    ET.SubElement(d, 'checksum').text = base + 'addons.xml.md5'
    ET.SubElement(d, 'datadir', zip='true').text = base
    meta = ET.SubElement(repo, 'extension', point='xbmc.addon.metadata')
    ET.SubElement(meta, 'summary', lang='en_GB').text = 'KONY STREAM add-on update repository'
    ET.SubElement(meta, 'description', lang='en_GB').text = 'Unofficial repository for KONY STREAM Kodi video add-on.'
    ET.SubElement(meta, 'platform').text = 'all'
    assets = ET.SubElement(meta, 'assets')
    ET.SubElement(assets, 'icon').text = 'icon.png'
    ET.SubElement(assets, 'fanart').text = 'fanart.jpg'
    ET.ElementTree(repo).write(repo_folder / 'addon.xml', encoding='utf-8', xml_declaration=True)
    shutil.copy2(addon_folder / 'resources/icon.png', repo_folder / 'icon.png')
    shutil.copy2(addon_folder / 'resources/fanart.jpg', repo_folder / 'fanart.jpg')

    out_repo = ROOT / repo_name
    with ZipFile(out_repo, 'w', ZIP_DEFLATED) as z:
        for p in repo_folder.iterdir():
            if p.is_file():
                z.write(p, repo_id + '/' + p.name)
    repo_dest = site / repo_id
    repo_dest.mkdir(exist_ok=True)
    shutil.copy2(out_repo, repo_dest / repo_name)
    shutil.copy2(out_repo, site / repo_name)

    index = ET.Element('addons')
    index.append(addon)
    index.append(repo)
    data = ET.tostring(index, encoding='utf-8', xml_declaration=True)
    (site / 'addons.xml').write_bytes(data)
    (site / 'addons.xml.md5').write_text(hashlib.md5(data).hexdigest(), encoding='ascii')
    (site / '.nojekyll').write_text('', encoding='utf-8')
    print('[OK] GitHub Pages site generated:', site)
    print('[OK] Repository ZIP:', out_repo)
    print('[INFO] Publish site/ to:', base)

if __name__ == '__main__':
    main()
