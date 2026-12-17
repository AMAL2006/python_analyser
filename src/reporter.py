# génération des rapports d'analyse aux formats TXT, JSON et HTML

import json
import os
from datetime import datetime

from scanner import format_size
from config import SUPPORTED_FORMATS


def _global_stats(scan_result, analyses, dependencies):
    # calcule les statistiques globales à afficher dans le rapport
    total_lines = sum(a.total_lines for a in analyses)
    total_code = sum(a.code_lines for a in analyses)
    total_comments = sum(a.comment_lines for a in analyses)
    total_blanks = sum(a.blank_lines for a in analyses)
    total_funcs = sum(len(a.functions) for a in analyses)
    total_classes = sum(len(a.classes) for a in analyses)
    return {
        "fichiers_python": len(scan_result.python_files),
        "fichiers_config": len(scan_result.config_files),
        "autres_fichiers": len(scan_result.other_files),
        "total_fichiers": scan_result.total_files,
        "taille_totale": format_size(scan_result.total_size),
        "repertoires": len(scan_result.directories),
        "fichiers_volumineux": len(scan_result.large_files),
        "lignes_totales": total_lines,
        "lignes_code": total_code,
        "lignes_commentaires": total_comments,
        "lignes_vides": total_blanks,
        "fonctions": total_funcs,
        "classes": total_classes,
        "modules_externes": len(dependencies.external_modules),
        "modules_stdlib": len(dependencies.stdlib_modules),
    }


def generate_txt(scan_result, analyses, dependencies, structure, largest_funcs, largest_classes):
    # génère un rapport au format texte
    lines = []
    lines.append("=" * 70)
    lines.append("RAPPORT D'ANALYSE DE PROJET PYTHON")
    lines.append("=" * 70)
    lines.append(f"Projet analysé : {scan_result.root}")
    lines.append(f"Date d'analyse : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    stats = _global_stats(scan_result, analyses, dependencies)
    lines.append("-" * 70)
    lines.append("STATISTIQUES GLOBALES")
    lines.append("-" * 70)
    for key, value in stats.items():
        lines.append(f"  {key:25s} : {value}")
    lines.append("")

    lines.append("-" * 70)
    lines.append("ARBORESCENCE DU PROJET")
    lines.append("-" * 70)
    lines.extend(structure.tree_lines)
    lines.append("")

    lines.append("-" * 70)
    lines.append("FICHIERS PYTHON ANALYSÉS")
    lines.append("-" * 70)
    for analysis in analyses:
        status = "ERREUR" if analysis.parse_error else "OK"
        lines.append(f"  [{status}] {analysis.relative_path}")
        lines.append(f"      lignes: {analysis.total_lines} "
                     f"(code: {analysis.code_lines}, "
                     f"commentaires: {analysis.comment_lines}, "
                     f"vides: {analysis.blank_lines})")
        lines.append(f"      fonctions: {len(analysis.functions)} "
                     f"classes: {len(analysis.classes)} "
                     f"imports: {len(analysis.imports)}")
        if analysis.parse_error:
            lines.append(f"      erreur: {analysis.parse_error}")
    lines.append("")

    lines.append("-" * 70)
    lines.append("PLUS GRANDES FONCTIONS")
    lines.append("-" * 70)
    for path, func in largest_funcs:
        lines.append(f"  {func.line_count:4d} lignes  {func.name}  ({path}:{func.lineno})")
    lines.append("")

    lines.append("-" * 70)
    lines.append("PLUS GRANDES CLASSES")
    lines.append("-" * 70)
    for path, cls in largest_classes:
        lines.append(f"  {cls.line_count:4d} lignes  {cls.name}  ({path}:{cls.lineno})")
    lines.append("")

    lines.append("-" * 70)
    lines.append("DÉPENDANCES")
    lines.append("-" * 70)
    lines.append(f"  Modules externes utilisés : {sorted(dependencies.external_modules)}")
    lines.append(f"  Modules stdlib utilisés   : {sorted(dependencies.stdlib_modules)}")
    lines.append(f"  Modules locaux            : {sorted(dependencies.local_modules)}")
    lines.append(f"  Déclarés dans requirements : {sorted(dependencies.declared)}")
    lines.append(f"  Déclarés mais non utilisés : {sorted(dependencies.unused_declared)}")
    lines.append(f"  Utilisés mais non déclarés : {sorted(dependencies.undeclared_used)}")
    lines.append("")

    lines.append("-" * 70)
    lines.append("POINTS D'ATTENTION")
    lines.append("-" * 70)
    if structure.warnings:
        for w in structure.warnings:
            lines.append(f"  - {w}")
    else:
        lines.append("  aucun point d'attention particulier")
    lines.append("")

    lines.append("=" * 70)
    lines.append("FIN DU RAPPORT")
    lines.append("=" * 70)

    return "\n".join(lines)


def generate_json(scan_result, analyses, dependencies, structure, largest_funcs, largest_classes):
    # génère un rapport au format JSON
    stats = _global_stats(scan_result, analyses, dependencies)

    data = {
        "projet": scan_result.root,
        "date": datetime.now().isoformat(),
        "statistiques": stats,
        "arborescence": structure.tree_lines,
        "fichiers": [
            {
                "chemin": a.relative_path,
                "lignes_totales": a.total_lines,
                "lignes_code": a.code_lines,
                "lignes_commentaires": a.comment_lines,
                "lignes_vides": a.blank_lines,
                "fonctions": len(a.functions),
                "classes": len(a.classes),
                "imports": len(a.imports),
                "erreur": a.parse_error,
                "vide": a.is_empty,
            }
            for a in analyses
        ],
        "plus_grandes_fonctions": [
            {
                "nom": f.name,
                "fichier": p,
                "ligne": f.lineno,
                "lignes": f.line_count,
            }
            for p, f in largest_funcs
        ],
        "plus_grandes_classes": [
            {
                "nom": c.name,
                "fichier": p,
                "ligne": c.lineno,
                "lignes": c.line_count,
            }
            for p, c in largest_classes
        ],
        "dependances": {
            "externes": sorted(dependencies.external_modules),
            "stdlib": sorted(dependencies.stdlib_modules),
            "locales": sorted(dependencies.local_modules),
            "declarees": sorted(dependencies.declared),
            "declarees_non_utilisees": sorted(dependencies.unused_declared),
            "utilisees_non_declarees": sorted(dependencies.undeclared_used),
        },
        "points_attention": structure.warnings,
    }

    return json.dumps(data, indent=2, ensure_ascii=False)


def _html_escape(text):
    # échappe les caractères spéciaux pour HTML
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def generate_html(scan_result, analyses, dependencies, structure, largest_funcs, largest_classes):
    # génère un rapport au format HTML
    stats = _global_stats(scan_result, analyses, dependencies)
    date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    rows_stats = "\n".join(
        f"<tr><td>{_html_escape(k)}</td><td>{_html_escape(v)}</td></tr>"
        for k, v in stats.items()
    )

    tree_html = "<br>".join(_html_escape(l) for l in structure.tree_lines)

    rows_files = "\n".join(
        f"<tr>"
        f"<td>{_html_escape(a.relative_path)}</td>"
        f"<td>{a.total_lines}</td>"
        f"<td>{a.code_lines}</td>"
        f"<td>{a.comment_lines}</td>"
        f"<td>{a.blank_lines}</td>"
        f"<td>{len(a.functions)}</td>"
        f"<td>{len(a.classes)}</td>"
        f"<td>{_html_escape(a.parse_error or '-')}</td>"
        f"</tr>"
        for a in analyses
    )

    rows_funcs = "\n".join(
        f"<tr><td>{_html_escape(f.name)}</td>"
        f"<td>{_html_escape(p)}</td>"
        f"<td>{f.lineno}</td>"
        f"<td>{f.line_count}</td></tr>"
        for p, f in largest_funcs
    )

    rows_classes = "\n".join(
        f"<tr><td>{_html_escape(c.name)}</td>"
        f"<td>{_html_escape(p)}</td>"
        f"<td>{c.lineno}</td>"
        f"<td>{c.line_count}</td></tr>"
        for p, c in largest_classes
    )

    warnings_html = "".join(
        f"<li>{_html_escape(w)}</li>" for w in structure.warnings
    ) or "<li>aucun point d'attention</li>"

    deps = dependencies
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Rapport d'analyse</title>
<style>
  body {{ font-family: sans-serif; margin: 2em; color: #222; }}
  h1, h2 {{ color: #2c3e50; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
  th, td {{ border: 1px solid #ccc; padding: 6px 10px; text-align: left; }}
  th {{ background: #f0f0f0; }}
  pre {{ background: #f6f6f6; padding: 1em; overflow-x: auto; }}
  .badge {{ display: inline-block; padding: 2px 6px; border-radius: 3px; }}
</style>
</head>
<body>
<h1>Rapport d'analyse de projet Python</h1>
<p><strong>Projet :</strong> {_html_escape(scan_result.root)}<br>
<strong>Date :</strong> {date}</p>

<h2>Statistiques globales</h2>
<table>
<tr><th>Indicateur</th><th>Valeur</th></tr>
{rows_stats}
</table>

<h2>Arborescence</h2>
<pre>{tree_html}</pre>

<h2>Fichiers Python analysés</h2>
<table>
<tr><th>Fichier</th><th>Lignes</th><th>Code</th><th>Commentaires</th><th>Vides</th><th>Fonctions</th><th>Classes</th><th>Erreur</th></tr>
{rows_files}
</table>

<h2>Plus grandes fonctions</h2>
<table>
<tr><th>Nom</th><th>Fichier</th><th>Ligne</th><th>Lignes</th></tr>
{rows_funcs}
</table>

<h2>Plus grandes classes</h2>
<table>
<tr><th>Nom</th><th>Fichier</th><th>Ligne</th><th>Lignes</th></tr>
{rows_classes}
</table>

<h2>Dépendances</h2>
<ul>
<li><strong>Externes :</strong> {_html_escape(', '.join(sorted(deps.external_modules)) or '-')}</li>
<li><strong>Stdlib :</strong> {_html_escape(', '.join(sorted(deps.stdlib_modules)) or '-')}</li>
<li><strong>Locales :</strong> {_html_escape(', '.join(sorted(deps.local_modules)) or '-')}</li>
<li><strong>Déclarées :</strong> {_html_escape(', '.join(sorted(deps.declared)) or '-')}</li>
<li><strong>Déclarées non utilisées :</strong> {_html_escape(', '.join(sorted(deps.unused_declared)) or '-')}</li>
<li><strong>Utilisées non déclarées :</strong> {_html_escape(', '.join(sorted(deps.undeclared_used)) or '-')}</li>
</ul>

<h2>Points d'attention</h2>
<ul>{warnings_html}</ul>

</body>
</html>"""


def write_report(content, output_path):
    # écrit le contenu du rapport dans un fichier
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return os.path.abspath(output_path)


def generate_report(fmt, scan_result, analyses, dependencies, structure,
                    largest_funcs, largest_classes, output_path):
    # dispatch vers le bon générateur selon le format demandé
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(f"format non supporté : {fmt}")

    if fmt == "txt":
        content = generate_txt(scan_result, analyses, dependencies, structure,
                               largest_funcs, largest_classes)
    elif fmt == "json":
        content = generate_json(scan_result, analyses, dependencies, structure,
                                largest_funcs, largest_classes)
    else:
        content = generate_html(scan_result, analyses, dependencies, structure,
                                largest_funcs, largest_classes)

    return write_report(content, output_path)