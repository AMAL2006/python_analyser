"""Tout ce qui est constantes et réglages vit ici

J'ai mis les seuils en haut pour qu'on puisse les changer sans
aller fouiller dans le reste du code
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Dossiers qu'on ne veut jamais voir dans l'analyse. La liste peut
# grandir au fil des projets mais ces cas couvrent 95% des besoins
EXCLUDED_DIRS = {
    ".git", ".hg", ".svn",
    "venv", ".venv", "env", ".env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".tox",
    "node_modules", "build", "dist", ".eggs",
    ".idea", ".vscode",
}

# Fichiers de config qu'on reconnaît Utilisé par le scanner pour
# les classer à part des autres fichiers
CONFIG_FILES = {
    "requirements.txt", "setup.py", "setup.cfg", "pyproject.toml",
    "Pipfile", "Pipfile.lock", "poetry.lock", "tox.ini",
    ".flake8", ".pylintrc", "mypy.ini", ".pre-commit-config.yaml",
    "MANIFEST.in",
}

# Noms de fichiers qu'on considère "principaux" dans un projet Python
# C'est arbitraire, mais ça marche bien pour repérer les points d'entrée
MAIN_FILES = {
    "main.py", "__main__.py", "app.py", "run.py", "manage.py",
    "wsgi.py", "asgi.py", "conftest.py", "__init__.py",
}

# Seuils par défaut Modifiables en ligne de commande
LARGE_FILE = 500          # lignes
NEARLY_EMPTY = 5          # lignes
LONG_FUNCTION = 50        # lignes

# Liste des modules de la stdlib distinguer
# une dépendance externe d'un import standard 
STDLIB = {
    "abc", "argparse", "ast", "asyncio", "base64", "bisect", "builtins",
    "calendar", "collections", "concurrent", "configparser", "contextlib",
    "copy", "csv", "ctypes", "dataclasses", "datetime", "decimal", "difflib",
    "dis", "email", "enum", "errno", "faulthandler", "filecmp", "fileinput",
    "fnmatch", "fractions", "ftplib", "functools", "gc", "getopt", "getpass",
    "gettext", "glob", "gzip", "hashlib", "heapq", "hmac", "html", "http",
    "imaplib", "importlib", "inspect", "io", "ipaddress", "itertools", "json",
    "keyword", "linecache", "locale", "logging", "lzma", "mailbox", "math",
    "mimetypes", "multiprocessing", "numbers", "operator", "os", "pathlib",
    "pickle", "pkgutil", "platform", "plistlib", "poplib", "posixpath",
    "pprint", "profile", "pstats", "pty", "pwd", "queue", "quopri", "random",
    "re", "readline", "reprlib", "resource", "sched", "secrets", "select",
    "selectors", "shelve", "shlex", "shutil", "signal", "site", "smtplib",
    "socket", "socketserver", "sqlite3", "ssl", "stat", "statistics",
    "string", "stringprep", "struct", "subprocess", "sys", "sysconfig",
    "tarfile", "tempfile", "textwrap", "threading", "time", "timeit",
    "tkinter", "token", "tokenize", "tomllib", "trace", "traceback",
    "tracemalloc", "tty", "turtle", "types", "typing", "unicodedata",
    "unittest", "urllib", "uuid", "venv", "warnings", "wave", "weakref",
    "webbrowser", "xml", "xmlrpc", "zipapp", "zipfile", "zipimport", "zlib",
    "zoneinfo",
}


@dataclass
class AnalyzerConfig:
    """Config passée de main() aux modules d'analyse"""

    root_path: str
    excluded_dirs: set[str] = field(default_factory=lambda: set(EXCLUDED_DIRS))
    large_file_threshold: int = LARGE_FILE
    empty_file_threshold: int = NEARLY_EMPTY
    long_function_threshold: int = LONG_FUNCTION
    report_format: str = "txt"
    output_path: str | None = None