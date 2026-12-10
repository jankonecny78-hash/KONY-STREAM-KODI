#!/usr/bin/env python3
"""Regenerate distributable files for the KONY STREAM Kodi repo."""
import shutil
import subprocess
import sys
import json
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BASE = "https://jankonecny78-hash.github.io/KONY-STREAM-KODI/"

def run(*args):
    subprocess.run([sys.executable,*args], cwd=ROOT, check=True)

if __name__ == "__main__":
    run("tools/build_release.py")
    run("tools/build_repository.py", "--base-url", BASE)
    docs=ROOT/"docs"
    if docs.exists():
        shutil.rmtree(docs)
    shutil.copytree(ROOT/"site", docs)
    # A separate public policy document for all Kodi instances.
    current_version = ET.parse(ROOT / "plugin.video.konystream" / "addon.xml").getroot().get("version")
    published_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    prior = ROOT / "release-history.json"
    history = {}
    if prior.exists():
        try:
            history = json.loads(prior.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    # Keep the original issue date when regenerating the SAME version.
    if current_version not in history:
        history[current_version] = published_at
    prior.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raw_changelog = (ROOT / 'plugin.video.konystream' / 'resources' / 'CHANGELOG.txt').read_text(encoding='utf-8')
    notes = [line.lstrip('•- ').strip() for line in raw_changelog.split('\n\n', 1)[0].splitlines() if line.startswith(('•', '- '))]
    manifest = {
        'latest_version': current_version,
        'released_at': history[current_version],
        'grace_days': 14,
        'release_notes': notes[:15],
        'free_update': True,
        'download_url': BASE + 'plugin.video.konystream/plugin.video.konystream-' + current_version + '.zip',
    }
    (docs / 'version.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (docs/"index.html").write_text(
        '<!doctype html><html lang="cs"><meta charset="utf-8"><title>KONY STREAM Kodi</title>'
        '<body><h1>KONY STREAM – Kodi repozitář</h1><p>Vývojová testovací verze.</p>'
        '<p><a href="repository.konystream-1.0.0.zip">Stáhnout Kodi repozitář</a></p>'
        '<p><a href="addons.xml">Metadata aktualizací Kodi</a></p></body></html>',
        encoding="utf-8")
    print("[OK] Verejny obsah repozitare pripraven ve slozce docs/")
    print("[INFO] Commit a push na GitHub, pote Kodi uvidi novou verzi po kontrole repozitare")
