"""Bundle the release wheel and the locked runtime into a self-contained download Worker."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import tomllib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "delivery"


def bundle(wheel: Path, requirements: str, output: Path) -> None:
    with ZipFile(wheel) as archive:
        if archive.testzip() or "andycraft/__main__.py" not in archive.namelist():
            raise ValueError("Invalid AndyCraft wheel")
    if "--hash=sha256:" not in requirements or any(
        line in {"LOCK", "LAUNCHER"} for line in requirements.splitlines()
    ):
        raise ValueError("Export the hashed runtime requirements from uv.lock")
    data = wheel.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    wheel_path = f"/dist/{digest}/{wheel.name}"
    template = (DELIVERY / "install.sh.in").read_text(encoding="utf-8")
    installer = (
        template.replace("@WHEEL_PATH@", wheel_path)
        .replace("@WHEEL_SHA256@", digest)
        .replace("@REQUIREMENTS@", requirements.strip())
    )
    module = (
        f"const INSTALLER = {json.dumps(installer, ensure_ascii=False)};\n"
        f"const WHEEL_BASE64 = {json.dumps(base64.b64encode(data).decode('ascii'))};\n"
        f"const WHEEL_PATH = {json.dumps(wheel_path)};\n"
        + (DELIVERY / "worker.mjs").read_text(encoding="utf-8")
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "install").write_text(installer, encoding="utf-8", newline="\n")
    (output / "worker.mjs").write_text(module, encoding="utf-8", newline="\n")
    print(f"Bundled {wheel_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    dist = args.dist
    bundle(
        dist / f"andycraft-{version}-py3-none-any.whl",
        (dist / "runtime.txt").read_text(encoding="utf-8-sig"),
        dist / "delivery",
    )


if __name__ == "__main__":
    main()
