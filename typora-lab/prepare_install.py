"""Prepare and verify an installable copy retaining the original bundle identity."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import plistlib
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/Applications/Typora.app')
STAGE = ROOT / 'Typora-Install.app'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    binary = SOURCE / 'Contents/MacOS/Typora'
    if digest(binary) != manifest['source_sha256']:
        raise SystemExit('Source changed since analysis; stop')
    if STAGE.exists():
        raise SystemExit('Install stage already exists; stop')
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = ROOT / 'backups' / stamp / 'Typora.app'
    backup.parent.mkdir(parents=True, exist_ok=False)
    subprocess.run(['ditto', str(SOURCE), str(backup)], check=True)
    assert digest(backup / 'Contents/MacOS/Typora') == manifest['source_sha256']
    subprocess.run(['ditto', str(SOURCE), str(STAGE)], check=True)
    original_key = (ROOT / 'original-public.pem').read_bytes()
    new_key = (ROOT / 'test-public.pem').read_bytes()
    raw = binary.read_bytes()
    assert len(original_key) == len(new_key) and raw.count(original_key) == 2
    (STAGE / 'Contents/MacOS/Typora').write_bytes(raw.replace(original_key, new_key))
    assert (STAGE / 'Contents/Info.plist').read_bytes() == (SOURCE / 'Contents/Info.plist').read_bytes()
    entitlements = ROOT / 'install-entitlements.plist'
    entitlements.write_bytes(plistlib.dumps({
        'com.apple.security.cs.allow-dyld-environment-variables': True,
        'com.apple.security.cs.allow-jit': True,
        'com.apple.security.cs.allow-unsigned-executable-memory': True,
    }))
    subprocess.run(['codesign', '--force', '--deep', '--sign', '-', '--entitlements',
                    str(entitlements), str(STAGE)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(STAGE)], check=True)
    result = {
        'original_sha256': manifest['source_sha256'],
        'install_sha256': digest(STAGE / 'Contents/MacOS/Typora'),
        'backup': str(backup),
        'stage': str(STAGE),
        'destination': str(SOURCE),
        'bundle_id': plistlib.loads((STAGE / 'Contents/Info.plist').read_bytes())['CFBundleIdentifier'],
        'stamp': stamp,
        'deployed': False,
    }
    (ROOT / 'install-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
