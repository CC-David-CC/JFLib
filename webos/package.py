"""Build the JFLib worker host and Kritzel with the documented scalar web target."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--build-dir", type=Path, required=True)
args = parser.parse_args()
out, build = args.output.resolve(), args.build_dir.resolve()
if any(p.is_relative_to(root) or p.exists() for p in (out, build)) or out == build or out in build.parents or build in out.parents:
    parser.error("choose two separate new directories outside the checkout")

def run(*cmd):
    return subprocess.check_output(cmd, cwd=root, text=True).strip()

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

if run("git", "status", "--porcelain"):
    parser.error("commit the source before building")
compiler = run("rustc", "-Vv")
if "0ef1bc386059596dada8fb65b50425aab2ea637a" not in compiler:
    parser.error("use the qualified Rust 1.100.0 toolchain")
linker = run("wasm-ld", "-flavor", "wasm", "--version")
if "0a5579eb649d3634a9c30ac873300cc2944fa070" not in linker:
    parser.error("use this toolchain's rust-lld under the name wasm-ld")
subprocess.run(["cargo", "fetch", "--locked", "--target", "wasm32-unknown-unknown"], cwd=root, check=True)
subprocess.run([sys.executable, "build_rs.py", "app", "Kritzel", "--target", "web", "--web-mode", "scalar",
                "--release", "-j", "2", "--out", str(build)], cwd=root, check=True)
def external_inputs(lock):
    return {(p["name"],p["version"],p["source"],p.get("checksum")) for p in tomllib.loads(lock.read_text())["package"] if "source" in p}
derived = build / "cargo-web-ws/Cargo.lock"
if external_inputs(derived) - external_inputs(root / "Cargo.lock"):
    raise ValueError("generated web workspace resolved dependencies outside the upstream lock")
site = build / "web/Kritzel"
if json.loads((site / "variants.json").read_text()) != {"scalar":"Kritzel.wasm"}:
    raise ValueError("expected the scalar browser edition")
out.mkdir(parents=True)
shutil.copytree(site, out / "native")
shutil.copyfile(root / "webos/app.mjs", out / "index.mjs")
shutil.copytree(root / "licenses", out / "legal/licenses")
for name in ("LICENSE-MIT", "LICENSE-APACHE", "THIRD_PARTY_NOTICES.md"):
    shutil.copyfile(root/name, out/"legal"/name)
shutil.copyfile(root/"apps/Kritzel/license.txt",out/"legal/Kritzel-MIT.txt")
files = [{"path": p.relative_to(out).as_posix(), "bytes":p.stat().st_size, "sha256":digest(p)}
         for p in sorted(out.rglob("*")) if p.is_file()]
receipt = {"schema":"webos-component-build/1", "component":"kritzel", "mode":"scalar",
           "sourceCommit":run("git","rev-parse","HEAD"), "sourceTree":run("git","rev-parse","HEAD^{tree}"),
           "cargoLockSHA256":digest(root/"Cargo.lock"), "derivedLockSHA256":digest(derived),
           "compiler":compiler, "linker":linker, "files":files}
(out/"component-build.json").write_text(json.dumps(receipt,indent=2)+"\n")
