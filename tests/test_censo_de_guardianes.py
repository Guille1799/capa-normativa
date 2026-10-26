"""El censo de guardianes: que enumere de verdad, y que NO apruebe por no haber podido mirar.

Los dos tests que importan de verdad son los de contar de MENOS, porque ése es el fallo que este
comprobador tiene prohibido: un censo que cuadra mientras un guardián está muerto es peor que no
tener censo, porque además tranquiliza.

Los dos salieron de fallos reales cometidos escribiéndolo el 2026-08-24:

  · `command: "python"` con el guion en `args`: cinco guardianes distintos de G
    (`prompt_router`, `doc_decision_gate`, `promesa_gate`, `vigilante_pre_commit`,
    `autohealth_monitor`) se colapsaban en un único `hook:usuario:python`.
  · PowerShell devolviendo cero tareas se leía como «no hay tareas» en vez de «no pude preguntar».
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

MODULO = Path(__file__).resolve().parent.parent / "scripts" / "aceptaciones" / "censo_de_guardianes.py"


def _cargar():
    spec = importlib.util.spec_from_file_location("censo_bajo_prueba", str(MODULO))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _settings(tmp_path: Path, hooks: dict) -> Path:
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    return f


# --- contar de MENOS: los dos fallos reales ---------------------------------


def test_dos_hooks_con_el_guion_en_args_son_dos_guardianes(tmp_path):
    """El fallo original: mirar sólo `command` los hacía uno solo, y uno podía morirse en silencio."""
    m = _cargar()
    f = _settings(tmp_path, {"Stop": [{"hooks": [
        {"command": "python", "args": ["C:/x/.claude/hooks/doc_decision_gate.py"]},
        {"command": "python", "args": ["C:/x/.claude/hooks/promesa_gate.py"]},
    ]}]})
    ids = m._hooks_de(f, "usuario")
    assert len(set(ids)) == 2, f"se colapsaron en {set(ids)}"
    assert "hook:usuario:doc_decision_gate.py" in ids
    assert "hook:usuario:promesa_gate.py" in ids


def test_el_guion_dentro_de_command_tambien_se_ve(tmp_path):
    m = _cargar()
    f = _settings(tmp_path, {"SessionStart": [{"hooks": [
        {"command": "python C:/x/.claude/hooks/inject_context.py"},
    ]}]})
    assert m._hooks_de(f, "usuario") == ["hook:usuario:inject_context.py"]


def test_una_fuente_que_no_contesta_es_ROJO_y_no_menos_guardianes(monkeypatch):
    """«No pude preguntar» no es «no hay». Es la trampa que el arnés existe para prohibir."""
    m = _cargar()

    def revienta():
        raise m.FuenteRota("el Programador no contesta")

    monkeypatch.setattr(m, "_tareas_programadas", revienta)
    ok, msg = m.censo_de_guardianes()
    assert ok is False
    assert "no se pudo enumerar" in msg
    assert "Programador" in msg


def test_cero_guardianes_es_ROJO_aunque_el_censo_este_impecable(monkeypatch):
    m = _cargar()
    monkeypatch.setattr(m, "guardianes", lambda: ([], []))
    ok, msg = m.censo_de_guardianes()
    assert ok is False
    assert "0 guardianes" in msg


# --- la ficha: qué cuenta como descrito -------------------------------------


def _con_censo(m, tmp_path: Path, texto: str, vivos: list[str], monkeypatch, existen=()):
    """`existen`: lo que existe sin ser guardian enumerado (una tarea binaria, una rutina)."""
    censo = tmp_path / "GUARDIANES.md"
    censo.write_text(texto, encoding="utf-8")
    monkeypatch.setattr(m, "CENSO", censo)
    monkeypatch.setattr(m, "guardianes", lambda: (vivos, []))
    monkeypatch.setattr(m, "existentes", lambda: (set(existen), []), raising=False)
    return m.censo_de_guardianes()


FICHA_BUENA = """# Censo

## `tarea:ralph-cn`
**Tipo:** ejecuta
**Si muere:** capa-normativa se queda sin tandas nocturnas y el tablero no avanza solo.
"""


def test_verde_cuando_cada_vivo_tiene_su_ficha(tmp_path, monkeypatch):
    m = _cargar()
    ok, msg = _con_censo(m, tmp_path, FICHA_BUENA, ["tarea:ralph-cn"], monkeypatch)
    assert ok is True, msg


FICHA_HOOK = """# Censo

**Techo:** {techo}

## `hook:usuario:a.py`
**Tipo:** vigila
**Si muere:** deja de parar los commits con una clave dentro y nadie lo nota.

## `hook:usuario:b.py`
**Tipo:** vigila
**Si muere:** deja de avisar de la decision sin doc y el doc se queda viejo.
"""


@pytest.mark.parametrize("texto, vivos, verde, dice", [
    (FICHA_HOOK.format(techo=2), ["hook:usuario:a.py", "hook:usuario:b.py"], True, ""),
    (FICHA_HOOK.format(techo=1), ["hook:usuario:a.py", "hook:usuario:b.py"], False, "retira uno antes de anadir"),
    (FICHA_HOOK.format(techo=3), ["hook:usuario:a.py", "hook:usuario:b.py"], False, "baja el techo a 2"),
    (FICHA_HOOK.replace("**Techo:** {techo}", ""), ["hook:usuario:a.py", "hook:usuario:b.py"], False, "no tiene"),
])
def test_el_techo_de_hooks_es_un_trinquete(tmp_path, monkeypatch, texto, vivos, verde, dice):
    """G, 2026-10-25: no entra una guarda que frena sin salir otra, y lo retirado no deja hueco. Rojo si un hook de mas,
    uno de menos sin bajar el techo, o un censo sin techo pasan en verde."""
    m = _cargar()
    ok, msg = _con_censo(m, tmp_path, texto, vivos, monkeypatch)
    assert ok is verde and dice in msg, msg


def test_una_cabecera_sin_si_muere_no_cuenta(tmp_path, monkeypatch):
    """Aprobar en vacío, en su forma documental: la cabecera está, el contenido no."""
    m = _cargar()
    texto = "# Censo\n\n## `tarea:ralph-cn`\n**Tipo:** ejecuta\n"
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is False
    assert "Si muere" in msg


def test_un_si_muere_demasiado_corto_no_cuenta(tmp_path, monkeypatch):
    m = _cargar()
    texto = "# Censo\n\n## `tarea:ralph-cn`\n**Tipo:** ejecuta\n**Si muere:** nada.\n"
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is False
    assert "consecuencia" in msg


def test_sin_tipo_no_cuenta(tmp_path, monkeypatch):
    m = _cargar()
    texto = ("# Censo\n\n## `tarea:ralph-cn`\n"
             "**Si muere:** capa-normativa se queda sin tandas nocturnas y nadie lo nota.\n")
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is False
    assert "Tipo" in msg


def test_un_guardian_nuevo_pone_el_censo_ROJO_solo(tmp_path, monkeypatch):
    """Lo que hace que el censo no envejezca: la lista sale de las fuentes, no del documento."""
    m = _cargar()
    ok, _ = _con_censo(m, tmp_path, FICHA_BUENA, ["tarea:ralph-cn"], monkeypatch)
    assert ok is True
    ok, msg = _con_censo(m, tmp_path, FICHA_BUENA,
                         ["tarea:ralph-cn", "tarea:recien-instalada"], monkeypatch)
    assert ok is False
    assert "tarea:recien-instalada" in msg


def test_el_censo_puede_tener_de_mas(tmp_path, monkeypatch):
    """`OllamaServe` no lo enumera el criterio, pero describirlo no puede poner nada rojo."""
    m = _cargar()
    texto = FICHA_BUENA + "\n## `tarea:OllamaServe`\n**Tipo:** sirve\n**Si muere:** la cadena de validacion con Ollama deja de responder.\n"
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch,
                         existen={"tarea:OllamaServe"})
    assert ok is True, msg


def test_una_ficha_de_algo_que_ya_no_existe_es_ROJO(tmp_path, monkeypatch):
    """La VUELTA. El 2026-10-16 el censo describia `eu-ralph` un mes despues de su baja, y dos
    tareas de JOB Assist tres dias despues de quitarlas, en verde: «de mas» se permitia sin mirar
    si existia."""
    m = _cargar()
    texto = FICHA_BUENA + ("\n## `tarea:JobHunter-Run`\n**Tipo:** ejecuta\n"
                           "**Si muere:** deja de correr el proceso de busqueda de empleo, con plazo.\n")
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is False
    assert "tarea:JobHunter-Run" in msg and "YA NO EXISTE" in msg


def test_el_ejemplo_entre_vallas_no_es_una_ficha(tmp_path, monkeypatch):
    """El ejemplo del formato iba entre vallas y pasaba por la ficha real de `tarea:ralph-cn`."""
    m = _cargar()
    texto = "# Censo\n\n```markdown\n" + FICHA_BUENA.split("\n", 2)[2] + "```\n"
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is False
    assert "tarea:ralph-cn" in msg


def test_un_encabezado_de_seccion_no_es_una_ficha(tmp_path, monkeypatch):
    """«## Hooks de `eu` (y su gemelo `eu-ralph`)» salia como la ficha `eu`; con la vuelta seria un
    rojo fantasma por algo que nadie escribio como ficha."""
    m = _cargar()
    texto = "# Censo\n\n## Hooks de `eu-political-observatory` (y su gemelo `eu-ralph`)\n\n" + \
        FICHA_BUENA.split("\n", 2)[2]
    ok, msg = _con_censo(m, tmp_path, texto, ["tarea:ralph-cn"], monkeypatch)
    assert ok is True, msg


# --- la máquina de verdad ----------------------------------------------------


@pytest.mark.maquina
def test_contra_la_maquina_real_enumera_las_cuatro_familias():
    """Sin fixtures: si aquí sale una familia a cero, la fuente se rompió."""
    m = _cargar()
    vivos, rotas = m.guardianes()
    assert not rotas, f"fuentes que no se pudieron enumerar: {rotas}"
    familias = {g.split(":")[0] for g in vivos}
    assert familias == {"hook", "tarea", "pre-commit", "tablero", "servicio"}, familias
    # los tres de Servy (2026-10-16); los cuatro tableros que quedan en la ronda (limpieza 26-oct); el resto, cinco
    minimo = {"servicio": 3, "tablero": 4}
    for familia in familias:
        assert sum(1 for g in vivos if g.startswith(familia + ":")) >= minimo.get(familia, 5), \
            f"{familia} sospechosamente vacia"


def _repo(tmp_path, nombre, hooks_path=None, en=".git/hooks"):
    import subprocess
    d = tmp_path / nombre
    d.mkdir()
    subprocess.run(["git", "init", "-q", str(d)], capture_output=True, timeout=60)
    if hooks_path is not None:
        subprocess.run(["git", "-C", str(d), "config", "core.hooksPath", str(hooks_path)], capture_output=True, timeout=60)
    return d


def test_el_pre_commit_se_busca_DONDE_LO_EJECUTA_GIT(tmp_path, monkeypatch):
    """2026-10-22: los repos con `core.hooksPath` a la carpeta compartida no contaban, y el censo salia verde con 9
    guardias recien puestas sin mirar."""
    m = _cargar()
    compartida = tmp_path / "githooks"
    compartida.mkdir()
    (compartida / "pre-commit").write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setattr(m, "GANCHOS_COMPARTIDOS", compartida)
    a = _repo(tmp_path, "a", hooks_path=compartida)
    b = _repo(tmp_path, "b")
    (b / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\n", encoding="utf-8")
    c = _repo(tmp_path, "c")
    fantasma = _repo(tmp_path, "fantasma", hooks_path="hooks")
    (fantasma / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\n", encoding="utf-8")
    assert m._pre_commit_de(a) == "pre-commit:compartido"
    assert m._pre_commit_de(b) == "pre-commit:b"
    assert m._pre_commit_de(c) is None
    assert m._pre_commit_de(fantasma) is None, "cuenta un gancho que git IGNORA"
    import subprocess
    (b / "x.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(b), "add", "x.txt"], capture_output=True, timeout=60)
    subprocess.run(["git", "-C", str(b), "-c", "user.name=x", "-c", "user.email=x@x", "-c", "core.hooksPath=/nada",
                    "commit", "-q", "-m", "x"], capture_output=True, timeout=60)
    subprocess.run(["git", "-C", str(b), "worktree", "add", "-q", str(tmp_path / "robot-de-b")], capture_output=True, timeout=60)
    assert m._pre_commit_de(tmp_path / "robot-de-b") == "pre-commit:b", "un worktree es el MISMO guardian que su repo"
