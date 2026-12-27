"""Inspect the public checkout and recursively unpack local release artifacts."""

import base64
import hashlib
import html
import io
import json
import re
import shutil
import subprocess
import tarfile
import unicodedata
import zipfile
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# SHA-256[:24] of restricted words, filenames and phrases after normalization.
BLOCKED_DIGESTS = {
    "0abd5fd418d9500d832c53df",
    "1c604cba21b606a9d6f1355c",
    "27d7eabe7eaf1437c4b628bf",
    "3280fd2b6def8d51e45a3c6b",
    "3621f26d3b3d02a28fc33612",
    "4702af853d2ee9db1747aba2",
    "4c99dabfc351571e8ad0f8db",
    "512ee7704c404c0cd383890b",
    "520645df3b33009c108bcc8b",
    "5e8b7dca6576b3fda84a0b32",
    "63bb3c8b20ceb7f8e292f800",
    "6546a935e4412c49606be858",
    "6e0dee0441f3559f17a7a5d5",
    "7364041537ce08786e84a2a8",
    "7b7c4715a3c7f72865b13c17",
    "7bd5daf5b8f255486c24c3bd",
    "8adaca57eb95bd8cab2f9a14",
    "9d44b649c5e2d4f19afaedf4",
    "a2aa111aefc40a378b0b0fe9",
    "a681287331e48a668d4fdd25",
    "b6c4ac412ac8822355239dd7",
    "bf13753f47062f0ff8d24d17",
    "c94dfa37ff498ab649c42c56",
    "daa88821eb7252ab3a2d1ce6",
    "eb3681c36fe3a93220790953",
    "f0aa7845601a36b12a4f56a7",
    "f0f3ee473b3d90664d5e2396",
    "fedb24c98f783a5d22564ae1",
    "5d7c0d5db0e890c1d4f2cf5a",
    "a0c7ec73f6d7f2b4f3e6de37",
    "27d7eabe7eaf1437c4b628bf",
    "847996a0d3d8a5a2dad7a64e",
    "9733afde111a23783a61b524",
    "8dd835b4f3c41ad0b44f7a70",
    "8adaca57eb95bd8cab2f9a14",
    "50efd18b34f789c29216dfb7",
    "ce50a0154feab0f1b2f59908",
    "ef0c9930fdbe965132c55d5b",
    "5c625117b5389ff38f1ef340",
    "95648b4276a5433d36acd80b",
    "01a063c0525a84925a793a42",
}


def _digest(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:24]


def _extract_candidates(text: str) -> set[str]:
    low = text.lower()
    words = re.findall(r"[a-z]+", low)
    idents = re.findall(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]", low)
    suffixes = re.findall(r"_[a-z0-9_.-]+\.json", low)
    cands = set(words) | set(idents) | set(suffixes)
    for n in (2, 3, 4):
        cands.update(" ".join(words[i : i + n]) for i in range(len(words) - n + 1))
    return cands


PUBLIC_HASHES = {
    "f404d3190750bbaa55329634",
    "7f53e54dec0f6ddf297d9326",
    "93f39157ac65d0a83ebe5e8b",
    "c9d966d8addc9715760defe8",
    "0ac78a2893847990465cd104",
    "2d283ef13e482abeeedfb524",
    "dbcc773b48928617fc5b41bf",
    "b7d051ea87c7dcc21515d732",
    "7945a998fd54b5e883f08806",
    "48fa164cd5bd9e06fb84efdf",
    "b0d997d1539811200ce84444",
    "384576a82ca7af9f7b91053e",
}
LICENSE = "d557539df68e771cc1eedcc9"
EMBED = re.compile(r"data:[^\s<>'\"]*?;base64,([^\s<>'\"\\]+)", re.I)
PRIVATE = re.compile(
    r"(?:/(?:users|home)/[\w.-]+/|[a-z]:[\\/]users[\\/][^/\\]+[\\/]|\w+_receipt\.json|\b(?:sealed_key|answers)\.(?:json|jsonl)\b)",
    re.I,
)
FULL_HASH = re.compile("[0-9a-f]{64}", re.I)


@lru_cache(maxsize=1024)
def issues(text):
    decomposed = unicodedata.normalize("NFKD", html.unescape(text)).casefold()
    low = "".join(c for c in decomposed if not unicodedata.combining(c))
    low = re.sub("[\u200b-\u200f\ufeff]", "", low)
    hits = {_digest(word) for word in _extract_candidates(low)} & BLOCKED_DIGESTS
    if PRIVATE.search(low):
        hits.add("private location or artifact")
    if any(_digest(h) not in PUBLIC_HASHES for h in FULL_HASH.findall(low)):
        hits.add("unreviewed digest")
    return sorted(hits)


@lru_cache(maxsize=16)
def pdf_text(data):
    parts = []
    for command in (["pdftotext", "-", "-"], ["pdfinfo", "-"]):
        if not shutil.which(command[0]):
            raise ValueError("missing " + command[0])
        parts.append(subprocess.check_output(command, input=data).decode())
    return "\n".join(parts)


def inspect(name, data, depth=0):
    """Return location and rule, never echo the offending content."""
    result = [(name, h) for h in issues(name)]
    if depth > 6:
        return result + [(name, "excessive nesting")]
    try:
        if data.startswith(b"PK") or name.endswith((".zip", ".whl")):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if len(z.namelist()) != len(set(z.namelist())):
                    result.append((name, "duplicate archive member"))
                for member in z.infolist():
                    if (
                        Path(member.filename).is_absolute()
                        or ".." in Path(member.filename).parts
                        or member.external_attr >> 28 == 10
                    ):
                        result.append((name, "unsafe archive member"))
                    result += inspect(name + "!" + member.filename, z.read(member), depth + 1)
            return result
        if name.endswith(".tar.gz"):
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                for member in archive:
                    if member.isfile():
                        result += inspect(name + "!" + member.name, archive.extractfile(member).read(), depth + 1)
                    elif not member.isdir():
                        result.append((name, "unsafe source member"))
            return result
        if name.endswith(".pdf") or data.startswith(b"%PDF"):
            text = pdf_text(data)
        else:
            text = data.decode("utf8")
            if name.endswith(".json"):
                text = json.dumps(json.loads(text), ensure_ascii=False)
        if name.endswith("LICENSES/CC-BY-4.0.txt") and _digest(text) == LICENSE:
            return result

        def embedded(match):
            result.extend(inspect(name + "#module", base64.b64decode(match[1], validate=True), depth + 1))
            return " "

        text = EMBED.sub(embedded, text)
        result += [(name, h) for h in issues(text)]
    except (
        ValueError,
        OSError,
        RuntimeError,
        subprocess.CalledProcessError,
        zipfile.BadZipFile,
        tarfile.TarError,
    ) as exc:
        result.append((name, "cannot decode " + type(exc).__name__))
    return result


def inventory(directory):
    return {
        p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).digest()
        for p in directory.rglob("*")
        if p.is_file() and not p.is_symlink()
    }


def distribution(directory):
    problems = []
    for file in sorted(directory.rglob("*")):
        if file.is_symlink():
            problems.append((str(file), "symlink"))
        elif file.is_file():
            problems += inspect("dist/" + file.relative_to(directory).as_posix(), file.read_bytes())
    for base in (directory, directory / "review"):
        if not base.exists():
            continue
        folder, archive = base / "anibench", base / "anibench.zip"
        if not folder.exists() and not archive.exists():
            continue
        if directory == ROOT / "dist":
            run = subprocess.run(
                ["node", str(ROOT / "scripts/pack.mjs"), "--check"] + (["--review"] if base != directory else []),
                capture_output=True,
            )
            if run.returncode:
                problems.append((folder.name, "stale offline build"))
        expanded = inventory(folder)
        try:
            with zipfile.ZipFile(archive) as z:
                packed = {p: hashlib.sha256(z.read(p)).digest() for p in z.namelist() if not p.endswith("/")}
            if not expanded or packed != {"anibench/" + p: h for p, h in expanded.items()}:
                problems.append((archive.name, "archive differs from expanded site"))
            site = inventory(ROOT / "site")
            expected = {p for p in site if not p.endswith((".mjs", ".json"))}
            if expected != set(expanded) or any(site[p] != expanded[p] for p in expected if not p.endswith(".html")):
                problems.append((folder.name, "unexpected or stale site assets"))
        except (OSError, zipfile.BadZipFile):
            problems.append((archive.name, "invalid or missing archive"))
    return problems


def check_release(root=ROOT):
    paths = (
        subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root)
        .decode()
        .split("\0")
    )
    problems = []
    for name in sorted(set(paths) - {""}):
        file = root / name
        if file.is_symlink() or not file.is_file():
            problems.append((name, "missing or symlink"))
        else:
            problems += inspect(name, file.read_bytes())
    return problems + distribution(root / "dist")


if __name__ == "__main__":
    errors = check_release()
    for path, rule in errors:
        print(path, rule)
    print(f"Release boundary: {len(errors)} violations")
    raise SystemExit(bool(errors))
