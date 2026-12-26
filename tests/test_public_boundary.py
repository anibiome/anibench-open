"""Public open-source boundary test: fail if any client name, internal receipt,
trade-secret ontology term, or internal model-debug prose appears anywhere in public surfaces."""
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_TARGETS = ["site", "paper", "docs", "src", "scripts", "README.md", "CHANGELOG.md"]
SKIP_DIRS = {".git", ".venv", "build", "dist", "__pycache__", ".ruff_cache", ".pytest_cache"}

# SHA-256[:24] digests of restricted client names, internal receipt filenames,
# trade-secret ontology terms, and internal debug phrases (hashed so no restricted
# literal appears inside the public test suite itself).
BLOCKED_DIGESTS = {
    "0abd5fd418d9500d832c53df",
    "1c604cba21b606a9d6f1355c",
    "27d7eabe7eaf1437c4b628bf",
    "3280fd2b6def8d51e45a3c6b",
    "3621f26d3b3d02a28fc33612",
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


def _iter_public_files():
    for rel in PUBLIC_TARGETS:
        target = ROOT / rel
        if not target.exists():
            continue
        if target.is_file():
            yield target
        else:
            for f in sorted(target.rglob("*")):
                if any(p in SKIP_DIRS for p in f.relative_to(ROOT).parts) or not f.is_file():
                    continue
                yield f


def test_public_open_source_boundary():
    violations = []
    for file in _iter_public_files():
        if file.suffix == ".pdf":
            if shutil.which("pdftotext"):
                text = subprocess.check_output(["pdftotext", str(file), "-"], text=True)
            else:
                continue
        else:
            text = file.read_text(errors="replace")
        for cand in _extract_candidates(text):
            if _digest(cand) in BLOCKED_DIGESTS:
                violations.append((str(file.relative_to(ROOT)), _digest(cand)))
    assert not violations, f"Public boundary violations detected: {violations}"
