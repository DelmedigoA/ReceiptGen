"""Capture and verify CLI replay inputs for a receipt imitation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, features

_RUNTIME = """import json, platform, sys
from PIL import features
print(json.dumps({
    "python": platform.python_version(),
    "implementation": sys.implementation.name,
    "platform": sys.platform,
    "machine": platform.machine(),
    "os_release": platform.release(),
    "imaging": {name: features.version(name) for name in ("jpg", "freetype2", "raqm")},
}))"""
_SOURCE = (".python-version", "README.md", "pyproject.toml", "uv.lock", "src")


def _sha256(path: Path) -> str:
    """Hash the exact bytes of a file."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _result(path: Path) -> dict[str, object]:
    """Fingerprint decoded pixels and the full structured sidecar."""
    with Image.open(path) as image:
        image_info = {
            "mode": image.mode,
            "size": list(image.size),
            "pixel_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
        }
    data = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    return {**image_info, "data_sha256": hashlib.sha256(encoded).hexdigest()}


def _capture(args: argparse.Namespace) -> None:
    """Snapshot the actual source, including uncommitted code and resources."""
    candidate = args.candidate.resolve()
    if candidate.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("replay comparisons require a PNG or JPEG candidate")
    settings = args.settings
    if settings[:1] == ["--"]:
        settings = settings[1:]
    if any(
        flag == "--"
        or flag.split("=")[0] in {"--out", "--count", "--seed", "-o", "-n"}
        or flag.startswith(("-o", "-n"))
        for flag in settings
    ):
        raise ValueError("pass the candidate path and seed via capture arguments")
    sidecar = json.loads(candidate.with_suffix(".json").read_text(encoding="utf-8"))
    if sidecar["seed"] != args.seed or sidecar["image"] != candidate.name:
        raise ValueError("candidate filename and seed must match its sidecar")

    root = args.project.resolve()
    inputs = args.inputs.resolve()
    inputs.mkdir(parents=True)
    paths = sorted(
        path
        for name in _SOURCE
        for path in ([root / name] if (root / name).is_file() else (root / name).rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    )
    with tarfile.open(inputs / "source.tar.gz", "w:gz") as archive:
        for path in paths:
            archive.add(path, arcname=path.relative_to(root), recursive=False)
    manifest = {
        "version": 1,
        "base_git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "source_sha256": _sha256(inputs / "source.tar.gz"),
        "files": {str(path.relative_to(root)): _sha256(path) for path in paths},
        "environment": {
            "python": platform.python_version(),
            "implementation": sys.implementation.name,
            "platform": sys.platform,
            "machine": platform.machine(),
            "os_release": platform.release(),
            "imaging": {name: features.version(name) for name in ("jpg", "freetype2", "raqm")},
        },
        "uv": subprocess.check_output(["uv", "--version"], text=True).strip(),
        "reference_sha256": _sha256(args.reference),
        "seed": args.seed,
        "settings": settings,
        "filename": candidate.name,
        "result": _result(candidate),
    }
    (inputs / "recipe.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _verify(args: argparse.Namespace) -> None:
    """Recreate the locked environment and verify the public CLI output."""
    archive_path = args.inputs / "source.tar.gz"
    recipe = json.loads((args.inputs / "recipe.json").read_text(encoding="utf-8"))
    expected_source = recipe["source_sha256"]
    if recipe["version"] != 1 or not expected_source or _sha256(archive_path) != expected_source:
        raise ValueError("unsupported recipe or source archive hash mismatch")
    uv_version = subprocess.check_output(["uv", "--version"], text=True).strip()
    if uv_version.split()[:2] != recipe["uv"].split()[:2]:
        raise ValueError(f"expected {recipe['uv']}, got {uv_version}")
    expected_reference = recipe["reference_sha256"]
    if args.reference and (not expected_reference or _sha256(args.reference) != expected_reference):
        raise ValueError("reference file hash mismatch")
    if args.candidate and _result(args.candidate) != recipe["result"]:
        raise ValueError("candidate pixels or receipt data differ from the recipe")
    with TemporaryDirectory(prefix="receiptgen-replay-") as temporary:
        directory = Path(temporary)
        source = directory / "project"
        with tarfile.open(archive_path) as archive:
            archive.extractall(source, filter="data")
        for name, expected in recipe["files"].items():
            if not expected or _sha256(source / name) != expected:
                raise ValueError(f"source file hash mismatch: {name}")
        environment = recipe["environment"]
        python_version = environment["python"]
        filename = Path(recipe["filename"])
        if filename.name != str(filename) or filename.suffix.lower() not in {
            ".png",
            ".jpg",
            ".jpeg",
        }:
            raise ValueError("invalid candidate filename in recipe")
        output = directory / filename
        uv_run = ["uv", "run", "--project", str(source), "--locked", "--python", python_version]
        env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(directory / "venv")}
        env.pop("VIRTUAL_ENV", None)
        env.pop("PYTHONPATH", None)
        runtime = subprocess.check_output(
            [*uv_run, "python", "-c", _RUNTIME], cwd=directory, env=env, text=True
        )
        if json.loads(runtime) != environment:
            raise ValueError(f"runtime differs from the recipe: {runtime.strip()}")
        subprocess.run(
            [
                *uv_run,
                "receiptgen",
                *recipe["settings"],
                "--seed",
                str(recipe["seed"]),
                "--json",
                "--out",
                str(output),
            ],
            cwd=directory,
            env=env,
            check=True,
        )
        if _result(output) != recipe["result"]:
            raise ValueError("replayed pixels or receipt data differ from the candidate")
    print("Verified decoded pixels and complete receipt JSON in a fresh locked environment.")


def main() -> None:
    """Capture draft replay inputs or verify an existing recipe."""
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    capture = subcommands.add_parser("capture")
    capture.add_argument("--project", type=Path, default=Path.cwd())
    capture.add_argument("--inputs", type=Path, required=True)
    capture.add_argument("--candidate", type=Path, required=True)
    capture.add_argument("--reference", type=Path, required=True)
    capture.add_argument("--seed", type=int, required=True)
    capture.add_argument("settings", nargs=argparse.REMAINDER)
    verify = subcommands.add_parser("verify")
    verify.add_argument("--inputs", type=Path, required=True)
    verify.add_argument("--candidate", type=Path)
    verify.add_argument("--reference", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "capture":
            _capture(args)
        else:
            _verify(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
