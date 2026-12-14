#!/usr/bin/env python3
"""Build and verify Infinix GT 20 Pro (X6871) patched LK images using the Fenrir engine."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import sys

# Locate Fenrir repository if adjacent or in parent hierarchy
_this_dir = Path(__file__).resolve().parent
_repo_root = _this_dir.parent
_candidate_paths = [
    _repo_root.parent / "Fenrir",
    _repo_root.parent.parent / "Fenrir",
    Path(r"C:\Users\Admin\Videos\Github\Fenrir"),
]

_fenrir_root = None
for p in _candidate_paths:
    if p.exists() and (p / "fenrir" / "engine.py").exists():
        _fenrir_root = p
        break

if _fenrir_root:
    sys.path.insert(0, str(_fenrir_root))
else:
    print("[-] Error: Fenrir engine repository not found.")
    print("    Please clone Fenrir alongside this repository:")
    print("    git clone https://github.com/sheikhmehraann/Fenrir.git")
    sys.exit(1)

try:
    import devices
    from fenrir.engine import FenrirEngine
    from tools.verify import verify_certificate_bypass, verify_headers, verify_patches
except ImportError as e:
    print(f"[-] Failed to import Fenrir modules: {e}")
    sys.exit(1)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def build_and_verify(codename: str, stock_path: Path, output_path: Path) -> bool:
    print(f"\n[*] Processing {codename} via Fenrir engine...")
    if not stock_path.exists():
        print(f"    [-] Stock file not found: {stock_path}")
        return False

    profile = devices.get_device_profile(codename)
    if not profile:
        print(f"    [-] Profile not found for codename: {codename}")
        return False

    engine = FenrirEngine(stock_path)
    engine.apply_device_profile(profile, apply_policy=True)
    engine.save(output_path, cert_mode=profile.cert_mode)

    # Verification
    v_engine = FenrirEngine(output_path)
    h_ok = verify_headers(v_engine.image)
    c_ok = verify_certificate_bypass(v_engine.image)
    p_ok = verify_patches(v_engine, codename)

    if h_ok and c_ok and p_ok:
        size = output_path.stat().st_size
        csum = sha256_file(output_path)
        print(f"    [+] {profile.name} VERIFIED")
        print(f"        Output: {output_path}")
        print(f"        Size:   {size:,} bytes")
        print(f"        SHA256: {csum}")
        return True
    else:
        print(f"    [!] Verification failed for {codename}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Build X6871 images using Fenrir engine")
    parser.add_argument(
        "--version",
        choices=["a15", "a14", "all"],
        default="all",
        help="Target Android version to build (default: all)",
    )
    args = parser.parse_args()

    targets = []
    if args.version in ("a15", "all"):
        targets.append(
            (
                "x6871_a15",
                _repo_root / "A15" / "lk-stock-backup.img",
                _repo_root / "A15" / "lk-patched.img",
            )
        )
    if args.version in ("a14", "all"):
        targets.append(
            (
                "x6871_a14",
                _repo_root / "A14" / "lk-stock-backup.img",
                _repo_root / "A14" / "lk-patched.img",
            )
        )

    all_passed = True
    for codename, stock_p, out_p in targets:
        ok = build_and_verify(codename, stock_p, out_p)
        if not ok:
            all_passed = False

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
