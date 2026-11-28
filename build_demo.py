"""Build the portable Windows demo ZIP: dist\\Ticket-Copilot-Demo-Windows.zip

Run it from the project folder with the project's .venv (it needs internet the first time):

    .\\.venv\\Scripts\\python.exe build_demo.py

The ZIP holds one folder, "Ticket Copilot Demo", with everything a reviewer needs:

    Start Ticket Copilot Demo.cmd   double-click to start (from portable_demo\\)
    README.txt                      the reviewer's quick start (from portable_demo\\)
    python\\                         Python's official "embeddable package" from python.org,
                                    plus the app's packages in python\\Lib\\site-packages
    app\\                            the app's code, templates, static files, and n8n workflow

Only the files listed in APP_FILES and APP_FOLDERS are copied, so your tickets.db, .env,
.venv, and saved launcher settings never get in. check_package() then scans every file
for anything that looks like a database, a key, a password hash, or a path on this computer.
"""

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

PROJECT = Path(__file__).parent
BUILD = PROJECT / "build"
DIST = PROJECT / "dist"
PACKAGE_NAME = "Ticket Copilot Demo"
ZIP_PATH = DIST / "Ticket-Copilot-Demo-Windows.zip"

APP_FILES = [
    "app.py", "database.py", "ai_drafts.py", "n8n_triage.py", "sign_in_limits.py",
    "launcher.py", "demo_launcher.py", "README.md",
]
APP_FOLDERS = ["templates", "static", "workflows"]

# The bundled Python must be the same version as this .venv's, because the packages that
# include compiled code (such as pydantic_core) are installed for this exact version.
PYTHON_VERSION = platform.python_version()
EMBED_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"


def download_embeddable_python():
    """Download python.org's embeddable Python once, and keep it in build\\cache for later builds."""
    cached = BUILD / "cache" / EMBED_URL.rsplit("/", 1)[1]
    if not cached.exists():
        print(f"Downloading {EMBED_URL}")
        cached.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(EMBED_URL, timeout=120) as response:
            data = response.read()
        cached.write_bytes(data)
    return cached


def check_signed_by_python(path):
    """Stop unless Windows confirms the file is signed by the Python Software Foundation."""
    command = (
        f"$s = Get-AuthenticodeSignature -LiteralPath '{path}'; "
        "\"$($s.Status)|$($s.SignerCertificate.Subject)\""
    )
    result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command],
                            capture_output=True, text=True, check=True)
    status, _, subject = result.stdout.strip().partition("|")
    if status != "Valid" or "Python Software Foundation" not in subject:
        sys.exit(f"{path.name} isn't validly signed by the Python Software Foundation ({status}, {subject}).")
    print(f"{path.name}: signature valid ({subject.split(',')[0]})")


def add_python(package):
    """Unpack the embeddable Python into python\\ and tell it where the packages and app code are."""
    python_folder = package / "python"
    with zipfile.ZipFile(download_embeddable_python()) as embed:
        embed.extractall(python_folder)
    check_signed_by_python(python_folder / "python.exe")

    # The ._pth file lists every folder Python imports from, and nothing else: it ignores
    # PYTHONPATH and any Python installed on the reviewer's computer. Paths are relative to it.
    major, minor = sys.version_info[:2]
    (python_folder / f"python{major}{minor}._pth").write_text(
        f"python{major}{minor}.zip\n.\nLib\\site-packages\n..\\app\n", encoding="utf-8"
    )


def add_packages(package):
    """Install requirements.txt (except pytest) into python\\Lib\\site-packages.

    The versions are pinned to the ones in this .venv, which the tests ran with.
    """
    runtime_requirements = BUILD / "runtime-requirements.txt"
    lines = (PROJECT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    runtime_requirements.write_text(
        "\n".join(line for line in lines if not line.lower().startswith("pytest")) + "\n", encoding="utf-8"
    )
    constraints = BUILD / "constraints.txt"
    frozen = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True)
    constraints.write_text(frozen.stdout, encoding="utf-8")

    site_packages = package / "python" / "Lib" / "site-packages"
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         "--only-binary=:all:", "--no-compile",  # no .pyc files: they'd record this computer's paths
         "--target", str(site_packages), "-r", str(runtime_requirements), "-c", str(constraints)],
        check=True,
    )
    # pip's "flask.exe" and "waitress-serve.exe" point at this .venv's Python, so they're no use
    # to the reviewer, and they'd contain this computer's paths.
    shutil.rmtree(site_packages / "bin", ignore_errors=True)


def add_app(package):
    """Copy only the listed app files and folders, plus the reviewer's .cmd and README.txt."""
    app_folder = package / "app"
    app_folder.mkdir()
    for name in APP_FILES:
        shutil.copy2(PROJECT / name, app_folder / name)
    for name in APP_FOLDERS:
        shutil.copytree(PROJECT / name, app_folder / name, ignore=shutil.ignore_patterns("__pycache__"))
    for path in (PROJECT / "portable_demo").iterdir():
        shutil.copy2(path, package / path.name)


def check_package(package):
    """Stop the build if any file could hold local data or credentials."""
    # Values that must never be inside the ZIP. The real values in this window's environment are
    # checked too (without printing them), in case they ended up in a copied file.
    forbidden_text = [str(PROJECT).encode(), str(Path.home()).encode()]
    forbidden_text += [os.environ[name].strip().encode() for name in
                       ("GEMINI_API_KEY", "N8N_TRIAGE_WEBHOOK_URL", "DEMO_PASSWORD_HASH", "SECRET_KEY")
                       if len(os.environ.get(name, "").strip()) >= 8]
    patterns = [
        re.compile(rb"AIza[0-9A-Za-z_\-]{35}"),  # a Google API key
        re.compile(rb"(scrypt|pbkdf2):[^\s\"'$]*\$[^\s\"'$]+\$[0-9a-f]{20,}"),  # a Werkzeug password hash
    ]
    problems = []
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(package)
        if path.suffix.lower() in (".db", ".sqlite", ".sqlite3", ".dat", ".env") or path.name.lower() == ".env":
            problems.append(f"{relative}: a database, settings, or .env file")
            continue
        data = path.read_bytes()
        if any(text.lower() in data.lower() for text in forbidden_text):
            problems.append(f"{relative}: contains a path on this computer or one of your settings")
        if any(pattern.search(data) for pattern in patterns):
            problems.append(f"{relative}: contains something that looks like an API key or password hash")
    if problems:
        sys.exit("Stopped: the package must not contain these:\n  " + "\n  ".join(problems))
    print("Checked every file: no databases, settings, keys, password hashes, or local paths.")


def smoke_test(package):
    """Start the bundled Python, outside the project folder, and import the whole app with it."""
    result = subprocess.run(
        [str(package / "python" / "python.exe"), "-c",
         "import sys, demo_launcher, google.genai; print('Bundled Python', sys.version.split()[0], 'imports the app')"],
        cwd=BUILD, capture_output=True, text=True,
    )
    if result.returncode != 0:
        sys.exit("The bundled Python couldn't import the app:\n" + result.stderr)
    print(result.stdout.strip())
    # Importing writes __pycache__ folders; leave them out, so the ZIP has only source files.
    for cache in list(package.rglob("__pycache__")):
        shutil.rmtree(cache)


def make_zip(package):
    """Zip the package folder, so the ZIP extracts to one "Ticket Copilot Demo" folder."""
    DIST.mkdir(exist_ok=True)
    ZIP_PATH.unlink(missing_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(package.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(package.parent))
    digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
    size_mb = ZIP_PATH.stat().st_size / 1_000_000
    print(f"\nBuilt {ZIP_PATH} ({size_mb:.1f} MB)\nSHA-256: {digest}")


def main():
    if sys.platform != "win32" or platform.machine() != "AMD64" or sys.prefix == sys.base_prefix:
        sys.exit("Run this with the project's .venv Python on 64-bit Windows: .\\.venv\\Scripts\\python.exe build_demo.py")

    package = BUILD / "demo" / PACKAGE_NAME
    shutil.rmtree(package.parent, ignore_errors=True)
    package.mkdir(parents=True)

    add_python(package)
    add_packages(package)
    add_app(package)
    smoke_test(package)
    check_package(package)
    make_zip(package)


if __name__ == "__main__":
    main()
