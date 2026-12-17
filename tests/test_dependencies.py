"""Tests du module dependencies."""

from __future__ import annotations

from src.dependencies import (
    _normalize,
    _top_level,
    analyze_dependencies,
    parse_requirements_file,
)
from src.parser import FileAnalysis, ImportInfo


def _analysis_with_imports(rel_path, imports):
    a = FileAnalysis(path=rel_path, relative_path=rel_path)
    a.imports = imports
    return a


def test_normalize_pep503():
    assert _normalize("Flask") == "flask"
    assert _normalize("my_pkg") == "my-pkg"
    assert _normalize("my.pkg") == "my-pkg"
    assert _normalize("My--Pkg") == "my-pkg"


def test_top_level():
    assert _top_level("requests.adapters") == "requests"
    assert _top_level("os") == "os"


def test_parse_requirements_file_basic(tmp_path):
    p = tmp_path / "requirements.txt"
    p.write_text(
        "# commentaire\n"
        "\n"
        "requests>=2.0\n"
        "Flask==2.3.0\n"
        "my_pkg[dev,test]==1.0\n"
        "package ; python_version >= '3.8'\n"
        "-r other.txt\n",
        encoding="utf-8",
    )
    assert parse_requirements_file(p) == {
        "requests",
        "flask",
        "my-pkg",
        "package",
    }


def test_parse_requirements_file_missing(tmp_path):
    assert parse_requirements_file(tmp_path / "nope.txt") == set()


def test_analyze_dependencies_classification(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("requests\nflask\n", encoding="utf-8")

    a1 = _analysis_with_imports(
        "mod.py",
        [
            ImportInfo(module="os", names=[], line=1),
            ImportInfo(module="requests.adapters", names=[], line=2),
            ImportInfo(module=".internal", names=["x"], line=3),
            ImportInfo(module="myproj.helpers", names=[], line=4),
        ],
    )

    report = analyze_dependencies(
        [a1], [req], project_name="myproj",
    )

    assert report.stdlib_modules == {"os"}
    assert report.external_modules == {"requests"}
    assert "myproj" in report.internal_modules
    assert any(m.startswith(".") for m in report.internal_modules)

    assert report.unused_requirements == {"flask"}
    assert report.undeclared_requirements == set()


def test_analyze_dependencies_undeclared(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("flask\n", encoding="utf-8")

    a = _analysis_with_imports(
        "m.py",
        [ImportInfo(module="requests", names=[], line=1)],
    )
    report = analyze_dependencies([a], [req], project_name="proj")
    assert report.undeclared_requirements == {"requests"}
    assert report.unused_requirements == {"flask"}


def test_analyze_dependencies_no_requirements(tmp_path):
    a = _analysis_with_imports(
        "m.py",
        [ImportInfo(module="requests", names=[], line=1)],
    )
    report = analyze_dependencies([a], [], project_name="proj")
    assert report.declared_requirements == set()
    assert report.external_modules == {"requests"}