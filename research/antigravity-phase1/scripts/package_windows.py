"""Build standalone Windows verification ZIP with SHA256SUMS, launchers, and full-byte CRC/hash verification."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

PHASE1 = Path(__file__).resolve().parent.parent
REPO_ROOT = PHASE1.parent.parent
DEFAULT_OUT = Path(r"C:\Users\tetsu\.gemini\antigravity\brain\46e80e52-8ecc-4bbb-82a8-03398a5714bd\scratch\Antigravity-Workshop-Phase1-Windows.zip")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build_zip(out_zip: Path):
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    entries = []  # (arcname, bytes)

    # 1. Include Three.js vendor files cleanly
    vendor_dir = REPO_ROOT / "vendor"
    for p in sorted(vendor_dir.rglob("*")):
        if p.is_file():
            rel = p.relative_to(REPO_ROOT).as_posix()
            entries.append((rel, p.read_bytes()))

    # 2. Include all research/antigravity-phase1 files
    for p in sorted(PHASE1.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = p.relative_to(REPO_ROOT).as_posix()
            entries.append((rel, p.read_bytes()))

    # 3. Convenience root launchers & instructions in ZIP root
    root_cmd = "@echo off\r\ncd /d \"%~dp0research\\antigravity-phase1\"\r\ncall START-ANTIGRAVITY-EXHIBITION.cmd\r\n"
    root_lan = "@echo off\r\ncd /d \"%~dp0research\\antigravity-phase1\"\r\ncall START-ANTIGRAVITY-LAN.cmd\r\n"
    instructions = (
        "3D Object Workshop - Antigravity Phase 1 Verification Package\n"
        "=============================================================\n"
        "1. Extract this ZIP into a fresh folder.\n"
        "2. Windows PC: Double-click START-ANTIGRAVITY-EXHIBITION.cmd (requires Python 3.10+, no pip installs needed).\n"
        "   If browser does not auto-open, visit http://127.0.0.1:8791/research/antigravity-phase1/viewer/\n"
        "3. iPhone Safari (Home LAN): Run START-ANTIGRAVITY-LAN.cmd, enter your PC's IPv4 address from ipconfig,\n"
        "   and open the printed URL on iPhone Safari on the same trusted Wi-Fi.\n"
        "4. Press Ctrl+C in the console window to stop.\n"
    )
    entries.append(("START-ANTIGRAVITY-EXHIBITION.cmd", root_cmd.encode("utf-8")))
    entries.append(("START-ANTIGRAVITY-LAN.cmd", root_lan.encode("utf-8")))
    entries.append(("INSTRUCTIONS.txt", instructions.encode("utf-8")))

    # 4. Generate SHA256SUMS and FILE-MANIFEST.json
    sums_lines = []
    manifest_rows = []
    for arc, data in sorted(entries, key=lambda x: x[0]):
        h = sha256_bytes(data)
        sums_lines.append(f"{h}  {arc}")
        manifest_rows.append({"path": arc, "bytes": len(data), "sha256": h})

    sums_bytes = ("\n".join(sums_lines) + "\n").encode("utf-8")
    manifest_bytes = (json.dumps({"files": manifest_rows, "count": len(manifest_rows)}, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    entries.append(("SHA256SUMS", sums_bytes))
    entries.append(("FILE-MANIFEST.json", manifest_bytes))

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc, data in entries:
            zf.writestr(arc, data)

    # 5. Independent re-read verification (CRC + every SHA256)
    with zipfile.ZipFile(out_zip, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"ZIP CRC failure: {bad}"
        names = zf.namelist()
        assert len(names) == len(set(names)), "Duplicate ZIP entries"
        parsed_sums = {}
        for line in zf.read("SHA256SUMS").decode("utf-8").splitlines():
            h, p = line.split("  ", 1)
            parsed_sums[p] = h
            assert sha256_bytes(zf.read(p)) == h, f"Hash mismatch inside ZIP: {p}"

    zbytes = out_zip.stat().st_size
    zhash = sha256_bytes(out_zip.read_bytes())
    summary = {
        "zipPath": str(out_zip),
        "zipBytes": zbytes,
        "zipSha256": zhash,
        "totalEntries": len(names),
        "verifiedHashes": len(parsed_sums),
        "crcPassed": True,
    }
    (PHASE1 / "data" / "package-summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    build_zip(target)
