"""NoBluff composite action. Never interpolate input strings into shell code."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "skills"
PROOF = ROOT / "proof_of_work/scripts"
REVIEW = ROOT / "evidence_code_review/scripts/review_tests.py"


def flag(name):
    value = os.environ[name].lower()
    if value not in ("true", "false"):
        raise ValueError(f"expected true or false for {name}")
    return value == "true"


def git(*args):
    return subprocess.check_output(["git", *args]).decode().strip("\n")


def check(script, *args):
    result = subprocess.run([sys.executable, script, *args], text=True, capture_output=True)
    # Prefix output to avoid interpreting test logs as workflow commands.
    for line in (result.stdout + result.stderr).splitlines():
        sys.stdout.write("| " + line + "\n")
    return result.returncode


def integrity(base):
    common = git("merge-base", base, "HEAD")
    names = git("diff", "--no-renames", "--name-only", "-z", common, "HEAD")
    codes = []
    with tempfile.TemporaryDirectory() as tmp:
        old, new = Path(tmp) / "base.py", Path(tmp) / "head.py"
        for name in names.split("\0"):
            path = Path(name)
            if path.suffix != ".py" or not (path.name.startswith("test") or
                                            path.name.endswith("_test.py")):
                continue
            sys.stdout.write(f"Reviewing {name!r}\n")
            for file, rev in ((old, common), (new, "HEAD")):
                exists = git("ls-tree", "-z", rev, "--", ":(literal)" + name)
                file.write_bytes(subprocess.check_output(["git", "show", rev + ":" + name])
                                 if exists else b"")
            codes.append(check(REVIEW, old, new))
    return codes


def main():
    strict = flag("NB_STRICT")
    base = os.environ["NB_BASE"]
    args = ["."]
    if base:
        base = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
        args.extend(["--since", base])
    if os.environ["NB_COMMAND"]:
        args.extend(["--test-command", os.environ["NB_COMMAND"]])
    minimum = os.environ.get("NB_MIN_PASSED", "")
    if minimum:
        # A configuration error must block even in advisory mode.
        if not minimum.isdecimal() or int(minimum) < 1:
            sys.stderr.write("min-passed must be a positive integer\n")
            return 1
        args.extend(["--min-passed", minimum])
    codes = []
    if flag("NB_INTEGRITY"):
        if not base:
            raise ValueError("test-integrity requires base and full history")
        codes.extend(integrity(base))
    codes.append(check(PROOF / "verify.py", *args))
    if flag("NB_COMPARE"):
        codes.append(check(PROOF / "compare_tests.py", "--", os.environ["NB_BEFORE"],
                           os.environ["NB_AFTER"]))
    if any(code not in (0, 2) for code in codes):
        return 1
    if 2 in codes:
        sys.stdout.write("::warning::NoBluff evidence incomplete or requires review\n")
        return int(strict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
