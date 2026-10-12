"""Install the verified stage, retaining the old app for rollback."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    path = ROOT / 'install-manifest.json'
    manifest = json.loads(path.read_text())
    stage = Path(manifest['stage'])
    target = Path('/Applications/Typora.app')
    binary = Path('Contents/MacOS/Typora')
    if manifest['deployed']:
        raise SystemExit('Already deployed')
    if digest(target / binary) != manifest['original_sha256']:
        raise SystemExit('Installed source has changed; stop')
    if digest(stage / binary) != manifest['install_sha256']:
        raise SystemExit('Stage has changed; stop')
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(stage)], check=True)
    temporary = target.parent / ('.Typora-install-' + manifest['stamp'] + '.app')
    rollback = target.parent / ('.Typora-before-public-key-' + manifest['stamp'] + '.app')
    if temporary.exists() or rollback.exists():
        raise SystemExit('Deployment paths already exist; stop')
    subprocess.run(['ditto', str(stage), str(temporary)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(temporary)], check=True)
    if digest(target / binary) != manifest['original_sha256']:
        raise SystemExit('Source changed during staging; stop')
    os.rename(target, rollback)
    try:
        os.rename(temporary, target)
        subprocess.run(['codesign', '--verify', '--deep', '--strict', str(target)], check=True)
        assert digest(target / binary) == manifest['install_sha256']
    except BaseException:
        if target.exists():
            os.rename(target, temporary)
        os.rename(rollback, target)
        raise
    manifest.update(deployed=True, rollback_bundle=str(rollback))
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    print('Installed:', target)
    print('Original retained:', rollback)
    print('Workspace backup:', manifest['backup'])


if __name__ == '__main__':
    main()
