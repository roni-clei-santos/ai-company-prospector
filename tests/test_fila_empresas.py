"""Tests for scripts/fila_empresas.py, registrar.py with a newer company spreadsheet and the browser-lab stop
on a local Mac (fictitious data only)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import fila_empresas  # noqa: E402
import registrar  # noqa: E402

HEADER = ["#", "Empresa", "Tipo", "Cidade/UF", "Evidência", "Confiança", "Serve para", "Observação", "Fonte"]
PARCIAL = """# Relatório parcial

## 5. Empresa por empresa (concluídas)
- #1 Loja Exemplo 1

## 6. Empresas que faltam processar (ordem combinada)

**Vaga — Certeza:** concluído (nenhuma restante).

**Freela/parceria white-label (2):** #3 Agência Exemplo 3, #4 Agência Exemplo 4

Ponto de retomada: **#3 Agência Exemplo 3** (depois, a #4 Agência Exemplo 4).

## 7. Observações importantes
- #9 Não é da seção 6
"""


def sheet(path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Empresas"
    ws.append(HEADER)
    for num, name, conf, serve in rows:
        ws.append([num, name, "Agência especialista", "Curitiba/PR", "case", conf, serve, "", "https://example.com"])
    wb.save(path)


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPECT_DIR", str(tmp_path))
    (tmp_path / "controle").mkdir()
    sheet(tmp_path / "empresas-teste-brasil.xlsx", [
        (1, "Loja Exemplo 1", "Certeza", "Vaga"), (2, "Loja Exemplo 2", "Certeza", "Vaga"),
        (3, "Agência Exemplo 3", "Certeza", "Freela/parceria white-label"),
        (4, "Agência Exemplo 4", "Certeza", "Freela/parceria white-label"),
    ])
    sheet(tmp_path / "empresas-teste-brasil-2.xlsx", [   # newer spreadsheet from /build-company-list
        (5, "Loja Nova 5", "Certeza", "Prospecção direta (loja)"),
        (6, "Agência Nova 6", "Provável", "Vaga"),
        (7, "Agência Nova 7", "Certeza", "Vaga + parceria"),
        (8, "Agência Nova 8", "Certeza", "Freela/parceria white-label"),
    ])
    (tmp_path / "perfil.local.md").write_text(
        '```yaml\nplanilha_empresas: "empresas-teste-brasil-2.xlsx"\ncurriculo_base: "cv.pdf"\n```\n', encoding="utf-8")
    (tmp_path / "relatorio-parcial.md").write_text(PARCIAL, encoding="utf-8")
    (tmp_path / "controle" / "progresso.json").write_text(json.dumps({"empresas": [
        {"numero": 1, "empresa": "Loja Exemplo 1", "status": "RASCUNHOS_CRIADOS"},
        {"numero": 2, "empresa": "Loja Exemplo 2", "status": "SEM_OPORTUNIDADE"},
    ], "historico": []}), encoding="utf-8")
    return tmp_path


def numbers(root):
    return [it["numero"] for it in fila_empresas.queue(root)]


def test_section6_first_then_new_sheet_in_prompt_order(project, capsys):
    # section 6 (#3, #4) first; then the new sheet by PROMPT 6.0: Vaga Certeza (#7), Vaga Provável (#6),
    # Freela (#8), Prospecção direta (#5). #1 and #2 are done.
    assert numbers(project) == [3, 4, 7, 6, 8, 5]
    assert fila_empresas.main(["--limite", "3"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out == ["#3 Agência Exemplo 3", "#4 Agência Exemplo 4", "#7 Agência Nova 7", "(3 de 6 pendentes)"]


def test_never_all_done_while_the_new_sheet_has_companies(project, capsys):
    prog = json.loads((project / "controle" / "progresso.json").read_text(encoding="utf-8"))
    prog["empresas"] += [{"numero": n, "empresa": "x", "status": "SEM_OPORTUNIDADE"} for n in (3, 4)]
    (project / "controle" / "progresso.json").write_text(json.dumps(prog), encoding="utf-8")
    (project / "relatorio-parcial.md").write_text(PARCIAL.replace("#3 Agência Exemplo 3, #4 Agência Exemplo 4", "")
                                                  .replace("Ponto de retomada: **#3 Agência Exemplo 3** (depois, a #4 Agência Exemplo 4).", ""),
                                                  encoding="utf-8")
    assert numbers(project) == [7, 6, 8, 5]
    for n in (5, 6, 7, 8):
        prog["empresas"].append({"numero": n, "empresa": "x", "status": "SEM_OPORTUNIDADE"})
    (project / "controle" / "progresso.json").write_text(json.dumps(prog), encoding="utf-8")
    assert fila_empresas.main([]) == 0
    assert capsys.readouterr().out.strip() == fila_empresas.EMPTY


def test_without_relatorio_parcial_uses_the_sheet(project):
    (project / "relatorio-parcial.md").unlink()
    assert numbers(project) == [7, 6, 8, 5]           # only the spreadsheet in planilha_empresas


def test_registrar_copies_a_new_company_into_relatorio_final(project):
    # relatorio-final.xlsx built from the OLD sheet (companies 1-4 only)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Empresas"
    ws.append(HEADER + [h for _, h, _ in registrar.COLUMNS])
    for n in range(1, 5):
        ws.append([n, f"Loja Exemplo {n}"] + [None] * (len(HEADER) - 2 + len(registrar.COLUMNS)))
    wb.save(project / "relatorio-final.xlsx")
    registrar.record_company({"numero": 7, "empresa": "Agência Nova 7", "status": "SEM_OPORTUNIDADE",
                              "data": "2026-11-15", "motivo": "nenhuma vaga"})
    rows = list(openpyxl.load_workbook(project / "relatorio-final.xlsx")["Empresas"].iter_rows(values_only=True))
    new = [r for r in rows[1:] if r[0] == 7]
    assert len(new) == 1 and new[0][1] == "Agência Nova 7" and new[0][6] == "Vaga + parceria"
    assert "SEM_OPORTUNIDADE" in new[0]
    prog = json.loads((project / "controle" / "progresso.json").read_text(encoding="utf-8"))
    assert 7 in {e["numero"] for e in prog["empresas"]}
    assert 7 not in numbers(project)


@pytest.mark.skipif(sys.platform != "darwin", reason="trava do browser lab só vale no macOS")
def test_browser_lab_stops_on_a_local_mac():
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
    out = subprocess.run([sys.executable, str(REPO / "tests" / "browser_lab" / "run_lab.py"), "--so", "macos",
                          "--browsers", "brave", "--out", "results"], capture_output=True, text=True, env=env, timeout=60)
    assert out.returncode == 1
    assert out.stderr.strip() == "browser lab não roda no macOS sem download; use o Linux do GitHub Actions"
