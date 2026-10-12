"""Prepare a local Typora 1.14.10 macOS test copy and a signed offline token."""
from pathlib import Path
import base64
import hashlib
import json
import os
import plistlib
import re
import secrets
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/Applications/Typora.app')
COPY = ROOT / 'Typora-Test.app'
EXPECTED_SHA256 = '71aebecaac7b21965c541113b6e0d9b792a095f44aa487a0a6366f224fcbb83a'
ALPHABET = 'L23456789ABCDEFGHJKMNPQRSTUVWXYZ'


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def checksum(body):
    return ''.join(ALPHABET[sum(ALPHABET.index(body[i]) for i in range(j, 16, 2)) % 32]
                   for j in (0, 1))


def main():
    openssl = shutil.which('openssl')
    if not openssl:
        raise SystemExit('openssl not found')
    original = (SOURCE / 'Contents/MacOS/Typora').read_bytes()
    if hashlib.sha256(original).hexdigest() != EXPECTED_SHA256:
        raise SystemExit('Different source binary: analyze the new version before patching')
    blocks = re.findall(rb'-----BEGIN PUBLIC KEY-----\n.*?-----END PUBLIC KEY-----\n',
                        original, flags=re.S)
    if len(blocks) != 2 or blocks[0] != blocks[1]:
        raise SystemExit('Expected identical embedded public keys in two architecture slices')
    if COPY.exists():
        raise SystemExit('Test copy already exists; refusing to overwrite it')
    private = ROOT / 'test-private.pem'
    public = ROOT / 'test-public.pem'
    if not private.exists():
        old_mask = os.umask(0o077)
        try:
            run(openssl, 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048',
                '-out', str(private))
        finally:
            os.umask(old_mask)
    public.write_bytes(run(openssl, 'pkey', '-in', str(private), '-pubout'))
    replacement = public.read_bytes()
    if len(replacement) != len(blocks[0]):
        raise SystemExit('Public key length mismatch')
    (ROOT / 'original-public.pem').write_bytes(blocks[0])
    shutil.copytree(SOURCE, COPY, symlinks=True, copy_function=shutil.copy2)
    binary = COPY / 'Contents/MacOS/Typora'
    binary.chmod(0o755)
    binary.write_bytes(original.replace(blocks[0], replacement))
    info_path = COPY / 'Contents/Info.plist'
    info = plistlib.loads(info_path.read_bytes())
    info['CFBundleIdentifier'] = 'local.typora.license-test'
    info['CFBundleDisplayName'] = 'Typora License Test'
    info_path.write_bytes(plistlib.dumps(info))
    entitlements = {
        'com.apple.security.get-task-allow': True,
        'com.apple.security.cs.allow-jit': True,
        'com.apple.security.cs.allow-unsigned-executable-memory': True,
    }
    (ROOT / 'test-entitlements.plist').write_bytes(plistlib.dumps(entitlements))
    body = ''.join(secrets.choice(ALPHABET) for _ in range(22))
    serial = body + checksum(body)
    license_code = '-'.join(serial[i:i + 6] for i in range(0, 24, 6))
    payload = {'email': 'local-test@example.com', 'license': license_code}
    message = ''.join(payload[k] for k in sorted(payload)).encode('utf-8')
    (ROOT / 'signed-message.bin').write_bytes(message)
    signature = run(openssl, 'dgst', '-sha256', '-sign', str(private),
                    str(ROOT / 'signed-message.bin'))
    (ROOT / 'signature.bin').write_bytes(signature)
    plain_json = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode()
    token = '+' + base64.b64encode(plain_json).decode() + '|' + base64.b64encode(signature).decode() + '#'
    (ROOT / 'activation-token.txt').write_text(token + '\n')
    payload['sig'] = base64.b64encode(signature).decode()
    (ROOT / 'signed-payload.json').write_text(json.dumps(payload, indent=2) + '\n')
    run(openssl, 'dgst', '-sha256', '-verify', str(public), '-signature',
        str(ROOT / 'signature.bin'), str(ROOT / 'signed-message.bin'))
    original_check = subprocess.run([openssl, 'dgst', '-sha256', '-verify',
                                    str(ROOT / 'original-public.pem'), '-signature',
                                    str(ROOT / 'signature.bin'), str(ROOT / 'signed-message.bin')],
                                   capture_output=True)
    assert original_check.returncode != 0, 'Original key unexpectedly accepted the test signature'
    metadata = {
        'source_sha256': EXPECTED_SHA256,
        'patched_binary_sha256_before_codesign': hashlib.sha256(binary.read_bytes()).hexdigest(),
        'public_key_occurrences_replaced': len(blocks),
        'public_key_size': len(replacement),
        'test_license': license_code,
        'openssl_test_key_accepts': True,
        'openssl_original_key_rejects': True,
        'runtime_verified': False,
    }
    (ROOT / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
