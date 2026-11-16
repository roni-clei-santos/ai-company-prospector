#!/usr/bin/env python3
"""The queue of companies still to process by /next-companies (read-only: it never writes anything).

Usage (from the project folder):
  python3 scripts/fila_empresas.py [--limite N]

Order:
  1. the "#N" companies of section 6 of relatorio-parcial.md, in the order they appear there;
  2. then every company of the spreadsheet in `planilha_empresas` (perfil.local.md) that is neither in that
     section 6 nor in controle/progresso.json > empresas, in the order of section 6.0 of the PROMPT
     (Vaga "Certeza" -> other Vaga -> Freela/parceria white-label -> Prospecção direta; inside each group, by "#").
Companies already in progresso.json > empresas never enter the queue.
Prints one line per company ("#N Nome"), or "Nenhuma empresa pendente." when the queue is empty.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import find_company_sheet, priority_group, project_root  # noqa: E402

EMPTY = "Nenhuma empresa pendente."


def _section6(text):
    m = re.search(r"^## 6\.[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def section6_items(text):
    """[(numero, nome)] of the '#N Name' items of section 6, in order (names end at ',' or end of line)."""
    out, seen = [], set()
    for m in re.finditer(r"#(\d+)\s+([^,\n*]+)", _section6(text)):
        num = int(m.group(1))
        if num not in seen:
            seen.add(num)
            out.append((num, m.group(2).strip().rstrip(".")))
    return out


def _col(header, *prefixes):
    for i, value in enumerate(header):
        v = str(value or "").strip().lower()
        if any(v.startswith(p) for p in prefixes):
            return i
    return None


def sheet_rows(path):
    """[{numero, empresa, serve_para, confianca}] of sheet "Empresas" (rows without a number or a name are skipped)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb["Empresas"] if "Empresas" in wb.sheetnames else wb.worksheets[0]
        rows = ws.iter_rows(values_only=True)
        header = next(rows, None) or []
        c_num, c_name = _col(header, "#"), _col(header, "empresa")
        c_serve, c_conf = _col(header, "serve para"), _col(header, "confian")
        out = []
        for row in rows:
            cell = lambda c: row[c] if c is not None and c < len(row) else None  # noqa: E731
            name = str(cell(c_name) or "").strip()
            try:
                num = int(cell(c_num))
            except (TypeError, ValueError):
                continue
            if name:
                out.append({"numero": num, "empresa": name, "serve_para": str(cell(c_serve) or ""),
                            "confianca": str(cell(c_conf) or "")})
        return out
    finally:
        wb.close()


def queue(root):
    root = Path(root)
    try:
        progress = json.loads((root / "controle" / "progresso.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        progress = {}
    done = set()
    for e in progress.get("empresas", []):
        try:
            done.add(int(e["numero"]))
        except (KeyError, TypeError, ValueError):
            pass
    parcial = root / "relatorio-parcial.md"
    first = section6_items(parcial.read_text(encoding="utf-8")) if parcial.exists() else []
    out = [{"numero": n, "empresa": name, "origem": "relatorio-parcial.md (seção 6)"} for n, name in first if n not in done]
    listed = done | {n for n, _ in first}
    sheet = find_company_sheet(root)
    if sheet:
        new = [r for r in sheet_rows(sheet) if r["numero"] not in listed]
        new.sort(key=lambda r: (priority_group(r["serve_para"], r["confianca"]), r["numero"]))
        out += [{"numero": r["numero"], "empresa": r["empresa"], "origem": sheet.name} for r in new]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fila de empresas pendentes do /next-companies (só leitura)")
    ap.add_argument("--limite", type=int, help="mostra só as N primeiras")
    args = ap.parse_args(argv)
    items = queue(project_root())
    total = len(items)
    if args.limite:
        items = items[: args.limite]
    if not items:
        print(EMPTY)
        return 0
    for it in items:
        print(f"#{it['numero']} {it['empresa']}")
    print(f"({len(items)} de {total} pendentes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
