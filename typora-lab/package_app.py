"""Package only the verified app, token, instructions, and checksums."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/Applications/Typora.app')
NAME = 'Typora-1.14.10-macOS-offline'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    manifest = json.loads((ROOT / 'install-manifest.json').read_text())
    if sha(SOURCE / 'Contents/MacOS/Typora') != manifest['install_sha256']:
        raise SystemExit('Source differs from verified installation')
    run('codesign', '--verify', '--deep', '--strict', str(SOURCE))
    dist = ROOT / 'dist'
    package = dist / NAME
    archive = dist / (NAME + '.zip')
    check_dir = dist / 'unpack-check'
    if any(p.exists() for p in (package, archive, check_dir)):
        raise SystemExit('Packaging output already exists; refusing to overwrite')
    package.mkdir(parents=True)
    run('ditto', '--noextattr', '--noqtn', str(SOURCE), str(package / 'Typora.app'))
    for filename in ('activation-token.txt', 'ACTIVATION.zh-CN.md'):
        shutil.copyfile(ROOT / filename, package / filename)
    files = ('Typora.app/Contents/MacOS/Typora', 'Typora.app/Contents/Info.plist',
             'activation-token.txt', 'ACTIVATION.zh-CN.md')
    (package / 'SHA256SUMS.txt').write_text(''.join(sha(package / f) + '  ' + f + '\n' for f in files))
    run('ditto', '-c', '-k', '--keepParent', '--norsrc', str(package), str(archive))
    run('ditto', '-x', '-k', str(archive), str(check_dir))
    extracted = check_dir / NAME
    run('shasum', '-a', '256', '-c', 'SHA256SUMS.txt', cwd=extracted)
    run('codesign', '--verify', '--deep', '--strict', str(extracted / 'Typora.app'))
    for path in extracted.rglob('*'):
        if path.is_file() and path.suffix == '.pem':
            raise SystemExit('Unexpected PEM in archive')
    checksum = sha(archive)
    (dist / (NAME + '.zip.sha256')).write_text(checksum + '  ' + archive.name + '\n')
    print(json.dumps({'archive': str(archive), 'bytes': archive.stat().st_size,
                      'sha256': checksum, 'extracted_checks_passed': True}, indent=2))


if __name__ == '__main__':
    main()
