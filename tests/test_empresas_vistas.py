"""Tests for scripts/empresas_vistas.py (fictitious data only)."""
import json
import sys
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import empresas_vistas  # noqa: E402


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPECT_DIR", str(tmp_path))
    (tmp_path / "controle").mkdir()
    return tmp_path


def sheet(path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Empresas"
    ws.append(["#", "Empresa", "Tipo", "Cidade/UF", "Evidência", "Confiança", "Serve para", "Observação", "Fonte"])
    for num, name, fonte in rows:
        ws.append([num, name, "Agência especialista", "Curitiba/PR", "case", "Certeza", "Vaga", "", fonte])
    wb.save(path)


def run(capsys, *args):
    assert empresas_vistas.main(list(args)) == 0
    return capsys.readouterr().out.strip()


def seen_file(project):
    return json.loads((project / "controle" / "empresas-vistas.json").read_text(encoding="utf-8"))


@pytest.fixture
def history(project):
    sheet(project / "empresas-teste-brasil.xlsx", [
        (1, "Agência Exemplo", "https://clutch.co/profile/agencia-exemplo"),
        (2, "Loja Exemplo 1 Ltda", "https://clutch.co/profile/loja-1"),
        (None, None, None),                                              # empty row
        (3, "Tech", "https://diretorio.test/tech"),
    ])
    sheet(project / "empresas-teste-brasil-2.xlsx", [
        (4, "Loja Exemplo 1", "https://outra.example.com/x"),            # same as #2 (normalized name)
        (5, "Consultoria Exemplo", "https://clutch.co/profile/consultoria"),
    ])
    (project / "controle" / "progresso.json").write_text(json.dumps({"empresas": [
        {"numero": 7, "empresa": "AGENCIA EXEMPLO", "status": "RASCUNHOS_CRIADOS"},   # duplicate of the sheet
        {"numero": 9, "empresa": "Integradora Exemplo", "status": "ERRO"},
    ]}), encoding="utf-8")
    (project / "controle" / "empresas-coletadas-2026-01-01-1000.json").write_text(json.dumps([
        {"empresa": "Loja Exemplo 2", "site": "https://www.lojadois.test"},
        {"empresa": "Loja Dois", "site": "https://lojadois.test/sobre"},          # same domain as above
    ]), encoding="utf-8")
    return project


def test_montar_no_duplicates_and_ignores_fonte_domain(history, capsys):
    out = run(capsys, "montar")
    data = seen_file(history)
    names = [e["nome_norm"] for e in data["empresas"]]
    assert sorted(names) == sorted(["agenciaexemplo", "lojaexemplo1", "tech", "consultoriaexemplo",
                                    "integradoraexemplo", "lojaexemplo2"])
    assert out == "Empresas já vistas: 6 (de 4 arquivos)"
    assert data["atualizado_em"]
    by_name = {e["nome_norm"]: e for e in data["empresas"]}
    assert by_name["lojaexemplo2"]["dominio"] == "lojadois.test"
    assert by_name["lojaexemplo2"]["origem"] == "controle/empresas-coletadas-2026-01-01-1000.json"
    # the "Fonte" column is evidence (clutch.co, a directory), never the company's domain
    assert all(e["dominio"] is None for e in data["empresas"] if e["origem"].endswith(".xlsx"))
    assert run(capsys, "checar", "Empresa Qualquer", "--site", "https://diretorio.test") == "NOVA"


def test_checar_vista_by_equal_name_ignoring_accents_and_case(history, capsys):
    run(capsys, "montar")
    assert run(capsys, "checar", "agencia EXEMPLO") == "VISTA"
    assert run(capsys, "checar", "Integradora Exemplo Ltda.") == "VISTA"


def test_checar_vista_by_same_domain_with_another_name(history, capsys):
    run(capsys, "montar")
    assert run(capsys, "checar", "Outro Nome Qualquer", "--site", "lojadois.test/contato") == "VISTA"
    assert run(capsys, "checar", "Loja Dois") == "VISTA"        # merged by domain, name kept after reload


def test_checar_is_not_substring(history, capsys):
    run(capsys, "montar")
    assert run(capsys, "checar", "Tech Solutions") == "NOVA"   # "Tech" was seen; "Tech Solutions" was not
    assert run(capsys, "checar", "Exemplo") == "NOVA"


def test_checar_builds_history_when_missing(history, capsys):
    assert not (history / "controle" / "empresas-vistas.json").exists()
    assert run(capsys, "checar", "Consultoria Exemplo") == "VISTA"
    assert (history / "controle" / "empresas-vistas.json").exists()


def test_status_rules(project, capsys):
    run(capsys, "iniciar", "--meta", "2")
    state = json.loads((project / "controle" / "busca-estado.json").read_text(encoding="utf-8"))
    assert set(state) == {"meta", "novas", "inicio", "ultima_nova", "buscas_sem_nova"}
    assert state["meta"] == 2 and state["novas"] == 0 and state["buscas_sem_nova"] == 0
    t0 = state["ultima_nova"]
    assert run(capsys, "status", "--agora", str(t0 + 10)) == "CONTINUAR"
    assert run(capsys, "status", "--agora", str(t0 + 300)) == "PARAR:SEM_NOVIDADE_5MIN"
    for _ in range(4):
        run(capsys, "registrar", "--resultado", "vazia")
    assert run(capsys, "status", "--agora", str(t0 + 10)) == "CONTINUAR"
    run(capsys, "registrar", "--resultado", "vazia")
    assert run(capsys, "status", "--agora", str(t0 + 10)) == "PARAR:5_BUSCAS_VAZIAS"
    run(capsys, "registrar", "--resultado", "nova", "--nome", "Loja Nova", "--site", "https://lojanova.test")
    state = json.loads((project / "controle" / "busca-estado.json").read_text(encoding="utf-8"))
    assert state["novas"] == 1 and state["buscas_sem_nova"] == 0
    assert run(capsys, "status", "--agora", str(state["ultima_nova"] + 10)) == "CONTINUAR"
    assert run(capsys, "checar", "loja nova") == "VISTA"        # registrar added it to the history
    assert run(capsys, "checar", "X", "--site", "lojanova.test") == "VISTA"
    run(capsys, "registrar", "--resultado", "nova", "--nome", "Loja Nova 2")
    assert run(capsys, "status", "--agora", str(state["ultima_nova"] + 10)) == "PARAR:META_ATINGIDA"


def test_iniciar_rejects_meta_out_of_range(project, capsys):
    assert empresas_vistas.main(["iniciar", "--meta", "0"]) == 2
    assert empresas_vistas.main(["iniciar", "--meta", "501"]) == 2
    assert not (project / "controle" / "busca-estado.json").exists()


def test_next_number_and_next_file(history, capsys):
    assert run(capsys, "proximo-numero") == "10"                # biggest is #9 in progresso.json
    assert run(capsys, "proximo-arquivo", "empresas-teste-brasil.xlsx") == "empresas-teste-brasil-3.xlsx"
    assert run(capsys, "proximo-arquivo", "empresas-vtex-portugal.xlsx") == "empresas-vtex-portugal.xlsx"
