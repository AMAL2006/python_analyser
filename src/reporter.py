"""génération du rapport final en txt, json ou html
le rapport est construit à partir d'un objet ReportData qui regroupe
tout ce que les autres modules ont produit chaque fonction render_*
prend ce ReportData et renvoie une string c'est main.py qui décide
ensuite si on l'écrit dans un fichier ou sur stdout
"""

from __future__ import annotations

import html
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .dependencies import DependencyReport
from .parser import FileAnalysis
from .scanner import ScanResult
from .structure import StructureReport


@dataclass
class ReportData:
    """ce que je passe à render_*() un seul objet tout dedans"""
    project_name: str
    project_root: str
    scan: ScanResult
    analyses: list[FileAnalysis]
    dependencies: DependencyReport
    structure: StructureReport
    config_extra: dict = field(default_factory=dict)


def _stats(data):
    """calcule les stats globales à partir des analyses 
    ce sont des sommes sur tous les fichiers je les recalcule ici
    plutôt que de les stocker comme ça on peut relancer le rendu
    plusieurs fois sans risque d'incohérence
    """
    analyses = data.analyses
    return {
        "fichiers_total": data.scan.total_files,
        "fichiers_python": len(data.scan.python_files),
        "fichiers_config": len(data.scan.config_files),
        "repertoires": len(data.scan.directories),
        "taille_totale_octets": data.scan.total_size,
        "lignes_total": sum(a.total_lines for a in analyses),
        "lignes_code": sum(a.code_lines for a in analyses),
        "lignes_commentaires": sum(a.comment_lines for a in analyses),
        "lignes_vides": sum(a.blank_lines for a in analyses),
        "fonctions": sum(len(a.functions) for a in analyses),
        "classes": sum(len(a.classes) for a in analyses),
        "imports": sum(len(a.imports) for a in analyses),
        "erreurs_syntaxe": sum(1 for a in analyses if a.parse_error),
        "erreurs_lecture": sum(1 for a in analyses if a.read_error),
    }


def _all_functions_and_classes(data):
    """renvoie top 5 fonctions top 5 classes triées par taille"""
    funcs = []
    classes = []
    for a in data.analyses:
        for f in a.functions:
            funcs.append((a.relative_path, f.name, f.length))
        for c in a.classes:
            classes.append((a.relative_path, c.name, c.length))

    funcs.sort(key=lambda x: -x[2])
    classes.sort(key=lambda x: -x[2])
    return funcs[:5], classes[:5]


def render_txt(data):
    """rapport texte lisible pensé pour être affiché dans un terminal"""
    stats = _stats(data)
    top_funcs, top_classes = _all_functions_and_classes(data)

    lines = []
    sep = "=" * 70

    lines.append(sep)
    lines.append(f" RAPPORT D'ANALYSE — {data.project_name}")
    lines.append(sep)
    lines.append(f"Racine : {data.project_root}")
    lines.append("")

    lines.append("--- STATISTIQUES GLOBALES ---")
    for key, value in stats.items():
        lines.append(f"  {key:.<30} {value}")
    lines.append("")

    lines.append("--- FICHIERS PYTHON ---")
    for a in data.analyses:
        note = ""
        if a.parse_error:
            note = f"  [SYNTAXE: {a.parse_error}]"
        elif a.read_error:
            note = f"  [LECTURE: {a.read_error}]"
        lines.append(
            f"  {a.relative_path} : {a.total_lines} lignes "
            f"({a.code_lines} code, {a.comment_lines} comm., {a.blank_lines} vides), "
            f"{len(a.functions)} fct, {len(a.classes)} cls, "
            f"{len(a.imports)} imports{note}"
        )
    lines.append("")

    lines.append("--- TOP 5 FONCTIONS ---")
    if top_funcs:
        for path, name, length in top_funcs:
            lines.append(f"  {name} ({path}) : {length} lignes")
    else:
        lines.append("  (aucune fonction trouvée)")
    lines.append("")

    lines.append("--- TOP 5 CLASSES ---")
    if top_classes:
        for path, name, length in top_classes:
            lines.append(f"  {name} ({path}) : {length} lignes")
    else:
        lines.append("  (aucune classe trouvée)")
    lines.append("")

    lines.append("--- DÉPENDANCES ---")
    deps = data.dependencies
    lines.append(f"  Standard     : {', '.join(sorted(deps.stdlib_modules)) or '(aucune)'}")
    lines.append(f"  Externes     : {', '.join(sorted(deps.external_modules)) or '(aucune)'}")
    lines.append(f"  Internes     : {', '.join(sorted(deps.internal_modules)) or '(aucune)'}")
    lines.append(f"  Déclarées    : {', '.join(sorted(deps.declared_requirements)) or '(aucune)'}")
    lines.append(f"  Non utilisées: {', '.join(sorted(deps.unused_requirements)) or '(aucune)'}")
    lines.append(f"  Non déclarées: {', '.join(sorted(deps.undeclared_requirements)) or '(aucune)'}")
    lines.append("")

    lines.append("--- ARBORESCENCE ---")
    lines.append(data.structure.tree)
    lines.append("")

    if data.structure.main_files:
        lines.append(f"Fichiers principaux : {', '.join(data.structure.main_files)}")
    if data.structure.large_files:
        lines.append(f"Fichiers volumineux : {', '.join(data.structure.large_files)}")
    if data.structure.empty_files:
        lines.append(f"Fichiers vides      : {', '.join(data.structure.empty_files)}")
    if data.structure.unused_dirs:
        lines.append(f"Dossiers sans .py   : {', '.join(data.structure.unused_dirs)}")
    lines.append("")

    lines.append("--- POINTS D'ATTENTION ---")
    if data.structure.warnings or data.scan.errors:
        for w in data.structure.warnings:
            lines.append(f"  ! {w}")
        for e in data.scan.errors:
            lines.append(f"  ! {e}")
    else:
        lines.append("  Rien de particulier à signaler.")
    lines.append("")
    lines.append(sep)
    return "\n".join(lines)


def render_json(data):
    """rapport json pour consommer les données depuis un autre outil"""
    # asdict() marche pour les dataclass mais les objets FileInfo
    # ne contiennent pas de set donc pas de souci de sérialisation
    # en revanche DependencyReport contient des sets on les convertit
    # en listes triées pour que ce soit stable et lisible
    obj = {
        "project_name": data.project_name,
        "project_root": data.project_root,
        "stats": _stats(data),
        "python_files": [asdict(a) for a in data.analyses],
        "dependencies": {
            "stdlib": sorted(data.dependencies.stdlib_modules),
            "external": sorted(data.dependencies.external_modules),
            "internal": sorted(data.dependencies.internal_modules),
            "declared": sorted(data.dependencies.declared_requirements),
            "unused": sorted(data.dependencies.unused_requirements),
            "undeclared": sorted(data.dependencies.undeclared_requirements),
        },
        "structure": {
            "tree": data.structure.tree,
            "main_files": data.structure.main_files,
            "large_files": data.structure.large_files,
            "empty_files": data.structure.empty_files,
            "unused_dirs": data.structure.unused_dirs,
            "warnings": data.structure.warnings,
        },
        "scan_errors": data.scan.errors,
    }
    return json.dumps(obj, indent=2, ensure_ascii=False)


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Rapport — {project}</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 1000px;
         margin: 2rem auto; color: #222; }}
 h1 {{ border-bottom: 3px solid #333; padding-bottom: .3rem; }}
 h2 {{ margin-top: 2rem; color: #444; }}
 table {{ border-collapse: collapse; width: 100%; margin: .5rem 0; }}
 th, td {{ border: 1px solid #ccc; padding: .4rem .6rem; text-align: left; }}
 th {{ background: #f2f2f2; }}
 pre {{ background: #f7f7f7; padding: 1rem; overflow: auto;
        border-radius: 6px; }}
 .warn {{ color: #b00; }}
</style></head><body>
<h1>Rapport d'analyse — {project}</h1>
<p><strong>Racine :</strong> {root}</p>
<h2>Statistiques globales</h2>
<table>{stats_rows}</table>
<h2>Fichiers Python</h2>
<table>
<tr><th>Fichier</th><th>Lignes</th><th>Code</th><th>Comm.</th>
<th>Vides</th><th>Fct</th><th>Cls</th><th>Imports</th></tr>
{files_rows}
</table>
<h2>Dépendances</h2>
<ul>{deps_rows}</ul>
<h2>Arborescence</h2>
<pre>{tree}</pre>
<h2>Points d'attention</h2>
<ul>{warnings}</ul>
</body></html>
"""


def render_html(data):
    """rapport html autonome sans dépendance externe"""
    stats_rows = "".join(
        f"<tr><th>{html.escape(k)}</th><td>{v}</td></tr>"
        for k, v in _stats(data).items()
    )

    files_rows = ""
    for a in data.analyses:
        files_rows += (
            f"<tr><td>{html.escape(a.relative_path)}</td>"
            f"<td>{a.total_lines}</td><td>{a.code_lines}</td>"
            f"<td>{a.comment_lines}</td><td>{a.blank_lines}</td>"
            f"<td>{len(a.functions)}</td><td>{len(a.classes)}</td>"
            f"<td>{len(a.imports)}</td></tr>"
        )

    deps = data.dependencies
    deps_rows = "".join(
        f"<li><strong>{k} :</strong> "
        f"{html.escape(', '.join(v) or '(aucune)')}</li>"
        for k, v in {
            "Standard": sorted(deps.stdlib_modules),
            "Externes": sorted(deps.external_modules),
            "Internes": sorted(deps.internal_modules),
            "Déclarées": sorted(deps.declared_requirements),
            "Non utilisées": sorted(deps.unused_requirements),
            "Non déclarées": sorted(deps.undeclared_requirements),
        }.items()
    )

    all_warnings = data.structure.warnings + data.scan.errors
    if all_warnings:
        warnings_html = "".join(
            f'<li class="warn">{html.escape(w)}</li>' for w in all_warnings
        )
    else:
        warnings_html = "<li>Rien de particulier à signaler.</li>"

    return _HTML_TEMPLATE.format(
        project=html.escape(data.project_name),
        root=html.escape(data.project_root),
        stats_rows=stats_rows,
        files_rows=files_rows,
        deps_rows=deps_rows,
        tree=html.escape(data.structure.tree),
        warnings=warnings_html,
    )


def render_report(data, fmt):
    """dispatch sur le bon render_* selon le format demandé"""
    fmt = fmt.lower()
    if fmt == "txt":
        return render_txt(data)
    if fmt == "json":
        return render_json(data)
    if fmt == "html":
        return render_html(data)
    raise ValueError(f"Format de rapport non supporté : {fmt}")


def write_report(data, fmt, output_path):
    """écrit le rapport dans un fichier et renvoie le chemin"""
    content = render_report(data, fmt)
    Path(output_path).write_text(content, encoding="utf-8")
    return output_path