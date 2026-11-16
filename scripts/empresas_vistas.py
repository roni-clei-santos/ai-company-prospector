#!/usr/bin/env python3
"""History of companies already seen, and the stop rules of /build-company-list.

Usage (from the project folder):
  python3 scripts/empresas_vistas.py montar
  python3 scripts/empresas_vistas.py checar "<nome>" [--site URL]       prints VISTA or NOVA
  python3 scripts/empresas_vistas.py iniciar --meta N
  python3 scripts/empresas_vistas.py registrar --resultado nova|vazia [--nome X] [--site URL] [--fonte F]
  python3 scripts/empresas_vistas.py status [--agora EPOCH]             prints CONTINUAR or PARAR:<motivo>
  python3 scripts/empresas_vistas.py proximo-numero                     next free number for column "#"
  python3 scripts/empresas_vistas.py proximo-arquivo <empresas-x-y.xlsx> first free name (-2, -3, ...)

montar: builds controle/empresas-vistas.json with every company already seen in
  - every empresas-*.xlsx in the project folder (sheet "Empresas", column "Empresa");
  - controle/progresso.json > empresas (any status);
  - controle/empresas-coletadas*.json (fields "empresa" and "site").
  Same normalized name OR same official-site domain = same company. The "Fonte" column is an evidence link
  (a directory, a job board...), so it is never used as the company's domain.
checar: VISTA when the normalized name is EQUAL to one already seen (not a substring) or the --site domain is
  equal to one already seen; otherwise NOVA. Always exits 0.
iniciar / registrar / status: the search state in controle/busca-estado.json. status says PARAR when
  META_ATINGIDA (novas >= meta), SEM_NOVIDADE_5MIN (300 s since the last new company) or 5_BUSCAS_VAZIAS
  (5 searches in a row without a new company).
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import domain, norm, project_root, write_json_atomic  # noqa: E402

SEEN = Path("controle") / "empresas-vistas.json"
STATE = Path("controle") / "busca-estado.json"
PROGRESS = Path("controle") / "progresso.json"
COLLECTED = Path("controle") / "empresas-coletadas.json"
MAX_IDLE_SECONDS = 300
MAX_EMPTY_SEARCHES = 5


def _site_domain(site):
    site = str(site or "").strip()
    if not site:
        return None
    if "://" not in site:
        site = "https://" + site
    return domain(site)


def _header_index(header, name):
    for i, value in enumerate(header):
        if str(value or "").strip().lower() == name.lower():
            return i
    return None


def _from_sheet(path):
    """[(nome, numero_or_None)] from sheet "Empresas" of a company spreadsheet."""
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:  # a corrupt or locked file must not stop the search
        print(f"  aviso: não consegui ler {path.name} ({exc.__class__.__name__})", file=sys.stderr)
        return []
    try:
        if "Empresas" not in wb.sheetnames:
            return []
        rows = wb["Empresas"].iter_rows(values_only=True)
        header = next(rows, None) or []
        col_name, col_num = _header_index(header, "Empresa"), _header_index(header, "#")
        if col_name is None:
            return []
        out = []
        for row in rows:
            name = row[col_name] if col_name < len(row) else None
            if name is None or not str(name).strip():
                continue
            num = row[col_num] if col_num is not None and col_num < len(row) else None
            out.append((str(name).strip(), num))
        return out
    finally:
        wb.close()


def _read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _sources(root):
    """Yield (origem, nome, site) for every company found in the project."""
    for sheet in sorted(root.glob("empresas-*.xlsx")):
        if sheet.name.startswith("~$"):  # Excel lock file
            continue
        for name, _ in _from_sheet(sheet):
            yield sheet.name, name, None
    progress = _read_json(root / PROGRESS, {})
    for e in progress.get("empresas", []) if isinstance(progress, dict) else []:
        if isinstance(e, dict) and str(e.get("empresa") or "").strip():
            yield PROGRESS.as_posix(), str(e["empresa"]).strip(), e.get("site")
    for path in sorted((root / "controle").glob("empresas-coletadas*.json")):
        data = _read_json(path, [])
        for e in data if isinstance(data, list) else []:
            if isinstance(e, dict) and str(e.get("empresa") or "").strip():
                yield (Path("controle") / path.name).as_posix(), str(e["empresa"]).strip(), e.get("site")


class Seen:
    """The list of seen companies, with name and domain indexes."""

    def __init__(self, items=()):
        self.items, self.names, self.domains = [], {}, {}
        for it in items:
            self.add(it["nome"], it.get("dominio"), it.get("origem", ""), it.get("nome_norm"))
            for other in it.get("outros_nomes", []):
                self.add(other, it.get("dominio"), it.get("origem", ""))

    def find(self, name, dom=None):
        n = norm(name)
        if n and n in self.names:
            return self.names[n]
        if dom and dom in self.domains:
            return self.domains[dom]
        return None

    def add(self, name, dom, origin, name_norm=None):
        n = norm(name) if name_norm is None else name_norm
        found = (self.names.get(n) if n else None) or (self.domains.get(dom) if dom else None)
        if found is not None:
            if dom and not found["dominio"]:
                found["dominio"] = dom
                self.domains.setdefault(dom, found)
            if n and n not in self.names:
                self.names[n] = found
                if n != found["nome_norm"]:
                    found.setdefault("outros_nomes", []).append(name)
            return False
        item = {"nome": name, "nome_norm": n, "dominio": dom or None, "origem": origin}
        self.items.append(item)
        if n:
            self.names[n] = item
        if dom:
            self.domains[dom] = item
        return True


def _save_seen(root, seen):
    path = root / SEEN
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, {"atualizado_em": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                             "empresas": seen.items})


def build_seen(root):
    seen, files = Seen(), set()
    for origin, name, site in _sources(root):
        files.add(origin)
        seen.add(name, _site_domain(site), origin)
    _save_seen(root, seen)
    return seen, len(files)


def load_seen(root):
    path = root / SEEN
    if not path.exists():
        return build_seen(root)[0]
    return Seen(_read_json(path, {}).get("empresas", []))


def load_state(root):
    state = _read_json(root / STATE, None)
    if not isinstance(state, dict) or "meta" not in state:
        return None
    return state


def stop_reason(state, now):
    if state["novas"] >= state["meta"]:
        return "META_ATINGIDA"
    if now - state["ultima_nova"] >= MAX_IDLE_SECONDS:
        return "SEM_NOVIDADE_5MIN"
    if state["buscas_sem_nova"] >= MAX_EMPTY_SEARCHES:
        return "5_BUSCAS_VAZIAS"
    return None


def next_number(root):
    """1 + the biggest number used in progresso.json > empresas and in column "#" of every empresas-*.xlsx."""
    biggest = 0
    progress = _read_json(root / PROGRESS, {})
    for e in progress.get("empresas", []) if isinstance(progress, dict) else []:
        try:
            biggest = max(biggest, int(e.get("numero")))
        except (TypeError, ValueError, AttributeError):
            pass
    for sheet in root.glob("empresas-*.xlsx"):
        if sheet.name.startswith("~$"):
            continue
        for _, num in _from_sheet(sheet):
            try:
                biggest = max(biggest, int(num))
            except (TypeError, ValueError):
                pass
    return biggest + 1


def next_file(root, name):
    """First free name: empresas-x-y.xlsx, else empresas-x-y-2.xlsx, -3, ..."""
    p = Path(name)
    stem, suffix = p.stem, p.suffix or ".xlsx"
    if not (root / p).exists():
        return p.as_posix()
    n = 2
    while (root / p.with_name(f"{stem}-{n}{suffix}")).exists():
        n += 1
    return p.with_name(f"{stem}-{n}{suffix}").as_posix()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Empresas já vistas e regras de parada do /build-company-list")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("montar", help="cria/atualiza controle/empresas-vistas.json")
    c = sub.add_parser("checar", help="imprime VISTA ou NOVA")
    c.add_argument("nome")
    c.add_argument("--site", default="")
    i = sub.add_parser("iniciar", help="cria controle/busca-estado.json")
    i.add_argument("--meta", type=int, required=True)
    r = sub.add_parser("registrar", help="chamado ao fim de cada busca")
    r.add_argument("--resultado", choices=["nova", "vazia"], required=True)
    r.add_argument("--nome", default="")
    r.add_argument("--site", default="")
    r.add_argument("--fonte", default="", help="fonte consultada nesta busca (vai para o resumo)")
    s = sub.add_parser("status", help="imprime CONTINUAR ou PARAR:<motivo>")
    s.add_argument("--agora", type=float, help="epoch (para testes)")
    sub.add_parser("proximo-numero", help='próximo número livre para a coluna "#"')
    f = sub.add_parser("proximo-arquivo", help="primeiro nome de planilha livre (-2, -3, ...)")
    f.add_argument("arquivo")
    args = ap.parse_args(argv)
    root = project_root()

    if args.cmd == "montar":
        seen, files = build_seen(root)
        print(f"Empresas já vistas: {len(seen.items)} (de {files} arquivos)")
        return 0

    if args.cmd == "checar":
        seen = load_seen(root)
        found = seen.find(args.nome, _site_domain(args.site))
        print("VISTA" if found else "NOVA")
        state = load_state(root)
        if found and state is not None:  # count it for the final summary
            done = state.setdefault("descartadas_vistas", [])
            if args.nome not in done:
                done.append(args.nome)
                write_json_atomic(root / STATE, state)
        return 0

    if args.cmd == "iniciar":
        if not 1 <= args.meta <= 500:
            print("A meta precisa ser um número inteiro de 1 a 500."); return 2
        now = int(time.time())
        (root / STATE).parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(root / STATE, {"meta": args.meta, "novas": 0, "inicio": now, "ultima_nova": now,
                                         "buscas_sem_nova": 0})
        print(f"Busca iniciada: meta de {args.meta} empresas novas.")
        return 0

    if args.cmd == "registrar":
        state = load_state(root)
        if state is None:
            print("Rode antes: python3 scripts/empresas_vistas.py iniciar --meta N"); return 2
        if args.fonte:
            state["ultima_fonte"] = args.fonte
        if args.resultado == "nova":
            state["novas"] += 1
            state["ultima_nova"] = int(time.time())
            state["buscas_sem_nova"] = 0
            if args.nome.strip():
                seen = load_seen(root)
                seen.add(args.nome.strip(), _site_domain(args.site), COLLECTED.as_posix())
                _save_seen(root, seen)
        else:
            state["buscas_sem_nova"] += 1
        write_json_atomic(root / STATE, state)
        print(f"Novas: {state['novas']} de {state['meta']}. Buscas seguidas sem nova: {state['buscas_sem_nova']}.")
        return 0

    if args.cmd == "status":
        state = load_state(root)
        if state is None:
            print("Rode antes: python3 scripts/empresas_vistas.py iniciar --meta N"); return 2
        reason = stop_reason(state, args.agora if args.agora is not None else time.time())
        print(f"PARAR:{reason}" if reason else "CONTINUAR")
        return 0

    if args.cmd == "proximo-numero":
        print(next_number(root))
        return 0

    if args.cmd == "proximo-arquivo":
        print(next_file(root, args.arquivo))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
