#!/usr/bin/env python3
"""Configure macOS CI signing and notarize a Tauri DMG."""
import argparse
import base64
import binascii
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time

SIGNING_DIR_NAME = "cskburn-macos-signing"
KEYCHAIN_FILENAME = "cskburn-signing.keychain-db"
NOTARY_KEY_FILENAME = "cskburn-notary-key.p8"
IDENTITY_RE = re.compile(r'^\s*\d+\)\s+([0-9A-Fa-f]{40})\s+"([^"]+)"', re.M)


def decode_base64_secret(value, name):
    compact = "".join(value.split())
    if not compact:
        raise RuntimeError(f"Secret {name} is empty")
    try:
        decoded = base64.b64decode(compact, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise RuntimeError(f"Secret {name} is not valid base64") from exc
    if not decoded:
        raise RuntimeError(f"Secret {name} decoded to empty bytes")
    return decoded


def decode_api_key(value):
    stripped = value.strip()
    data = (stripped + "\n").encode() if stripped.startswith("-----BEGIN ") else decode_base64_secret(value, "APPLE_API_KEY_P8_BASE64")
    if b"-----BEGIN PRIVATE KEY-----" not in data or b"-----END PRIVATE KEY-----" not in data:
        raise RuntimeError("APPLE_API_KEY_P8_BASE64 does not contain a PEM private key")
    return data


def write_private_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)


def command_output(*command):
    return subprocess.check_output(command, text=True, timeout=30)


def resolve_identity(output, requested=""):
    identities = IDENTITY_RE.findall(output)
    if requested:
        matches = [(sha1.upper(), name) for sha1, name in identities
                   if requested.lower() in (sha1.lower(), name.lower())]
        if len(matches) != 1:
            raise RuntimeError("MACOS_SIGN_IDENTITY did not match exactly one imported identity")
        selected = matches[0]
    else:
        matches = [(sha1.upper(), name) for sha1, name in identities
                   if name.startswith("Developer ID Application:")]
        if len(matches) != 1:
            raise RuntimeError("Expected exactly one Developer ID Application identity")
        selected = matches[0]
    if not selected[1].startswith("Developer ID Application:"):
        raise RuntimeError("MACOS_SIGN_IDENTITY must be a Developer ID Application certificate")
    return selected[0]


def append_github_env(values):
    env_file = os.environ.get("GITHUB_ENV")
    if not env_file:
        raise RuntimeError("GITHUB_ENV is required on GitHub Actions")
    with Path(env_file).open("a", encoding="utf-8") as stream:
        for key, value in values.items():
            if "\n" in value or "\r" in value:
                raise RuntimeError(f"Unexpected newline in {key}")
            stream.write(f"{key}={value}\n")


def prepare_ci_signing(mode):
    if mode == "adhoc":
        return
    required = {
        "MACOS_CERT_P12_BASE64": os.environ.get("MACOS_CERT_P12_BASE64", "").strip(),
        "MACOS_CERT_PASSWORD": os.environ.get("MACOS_CERT_PASSWORD", ""),
    }
    if mode == "sign" and not required["MACOS_CERT_P12_BASE64"]:
        if required["MACOS_CERT_PASSWORD"] or os.environ.get("MACOS_SIGN_IDENTITY", "").strip():
            raise RuntimeError("MACOS_CERT_P12_BASE64 is missing from an incomplete signing configuration")
        print("::warning::macOS signing certificate is not configured, using ad-hoc signing", flush=True)
        return
    if mode == "notarize":
        required.update({
            "APPLE_API_KEY_P8_BASE64": os.environ.get("APPLE_API_KEY_P8_BASE64", "").strip(),
            "APPLE_API_KEY_ID": os.environ.get("APPLE_API_KEY_ID", "").strip(),
            "APPLE_API_ISSUER_ID": os.environ.get("APPLE_API_ISSUER_ID", "").strip(),
        })
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError("Missing macOS signing secrets: " + ", ".join(missing))

    runner_temp = os.environ.get("RUNNER_TEMP")
    if not runner_temp:
        raise RuntimeError("RUNNER_TEMP is required")
    signing_dir = Path(runner_temp) / SIGNING_DIR_NAME
    shutil.rmtree(signing_dir, ignore_errors=True)
    signing_dir.mkdir(mode=0o700, parents=True)
    keychain = signing_dir / KEYCHAIN_FILENAME
    p12 = signing_dir / "certificate.p12"
    keychain_password = secrets.token_hex(24)
    write_private_file(p12, decode_base64_secret(required["MACOS_CERT_P12_BASE64"], "MACOS_CERT_P12_BASE64"))
    try:
        subprocess.run(["security", "create-keychain", "-p", keychain_password, str(keychain)], check=True, timeout=30)
        subprocess.run(["security", "set-keychain-settings", "-lut", "21600", str(keychain)], check=True, timeout=30)
        subprocess.run(["security", "unlock-keychain", "-p", keychain_password, str(keychain)], check=True, timeout=30)
        subprocess.run(["security", "import", str(p12), "-P", required["MACOS_CERT_PASSWORD"], "-A", "-t", "cert", "-f", "pkcs12", "-k", str(keychain)], check=True, timeout=30)
        subprocess.run(["security", "set-key-partition-list", "-S", "apple-tool:,apple:,codesign:", "-s", "-k", keychain_password, str(keychain)], check=True, timeout=30)
    finally:
        p12.unlink(missing_ok=True)

    existing = [line.strip().strip('"') for line in command_output("security", "list-keychains", "-d", "user").splitlines() if line.strip()]
    search_list = [str(keychain)] + [item for item in existing if item != str(keychain)]
    subprocess.run(["security", "list-keychains", "-d", "user", "-s", *search_list], check=True, timeout=30)
    identity = resolve_identity(command_output("security", "find-identity", "-v", "-p", "codesigning", str(keychain)), os.environ.get("MACOS_SIGN_IDENTITY", "").strip())
    values = {"MACOS_SIGNING_IDENTITY": identity, "MACOS_SIGNING_KEYCHAIN": str(keychain)}
    if mode == "notarize":
        notary_key = signing_dir / NOTARY_KEY_FILENAME
        write_private_file(notary_key, decode_api_key(required["APPLE_API_KEY_P8_BASE64"]))
        values.update({
            "MACOS_NOTARY_KEY_PATH": str(notary_key),
            "MACOS_NOTARY_KEY_ID": required["APPLE_API_KEY_ID"],
            "MACOS_NOTARY_ISSUER_ID": required["APPLE_API_ISSUER_ID"],
        })
    append_github_env(values)
    print(f"Configured macOS signing identity {identity}", flush=True)


def cleanup_ci_signing():
    runner_temp = os.environ.get("RUNNER_TEMP", "")
    keychain = os.environ.get("MACOS_SIGNING_KEYCHAIN", "")
    if not keychain and runner_temp:
        keychain = str(Path(runner_temp) / SIGNING_DIR_NAME / KEYCHAIN_FILENAME)
    if keychain:
        subprocess.run(["security", "delete-keychain", keychain], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    if runner_temp:
        shutil.rmtree(Path(runner_temp) / SIGNING_DIR_NAME, ignore_errors=True)


def retry(command, attempts=5, delay=15, timeout=120):
    last = None
    for attempt in range(attempts):
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0:
            return result
        last = result
        if attempt + 1 < attempts:
            time.sleep(delay)
    detail = ((last.stderr or last.stdout) if last else "").strip()
    raise RuntimeError(f"Command failed after {attempts} attempts: {detail}")


def notarize(dmg):
    key = os.environ["MACOS_NOTARY_KEY_PATH"]
    key_id = os.environ["MACOS_NOTARY_KEY_ID"]
    issuer = os.environ["MACOS_NOTARY_ISSUER_ID"]
    result = subprocess.run([
        "xcrun", "notarytool", "submit", str(dmg), "--key", key,
        "--key-id", key_id, "--issuer", issuer, "--wait", "--timeout", "25m",
        "--output-format", "json",
    ], capture_output=True, text=True, timeout=1800)
    try:
        payload = json.loads(result.stdout) if result.stdout.strip() else {}
    except ValueError:
        payload = {}
    if result.returncode != 0 or payload.get("status") != "Accepted":
        details = (result.stderr or result.stdout).strip()
        if payload.get("id"):
            log = subprocess.run(["xcrun", "notarytool", "log", payload["id"], "--key", key, "--key-id", key_id, "--issuer", issuer], capture_output=True, text=True, timeout=120)
            if log.returncode == 0 and log.stdout.strip():
                details += "\n" + log.stdout
        raise RuntimeError(f"Apple notarization failed: {details}")
    retry(["xcrun", "stapler", "staple", str(dmg)])
    subprocess.run(["xcrun", "stapler", "validate", str(dmg)], check=True, timeout=60)
    print(f"Notarized and stapled {dmg}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare-ci-signing", choices=("adhoc", "sign", "notarize"))
    group.add_argument("--cleanup-ci-signing", action="store_true")
    group.add_argument("--notarize", type=Path)
    args = parser.parse_args()
    if args.prepare_ci_signing:
        prepare_ci_signing(args.prepare_ci_signing)
    elif args.cleanup_ci_signing:
        cleanup_ci_signing()
    else:
        notarize(args.notarize)


if __name__ == "__main__":
    main()
