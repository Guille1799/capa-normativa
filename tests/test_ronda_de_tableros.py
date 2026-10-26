"""La ronda de tableros: que sepa ponerse ROJA, y que no apruebe en vacío.

`ronda-de-tableros` no se puede verificar con `aceptacion.py --verifica` —está en `SIN_MUTACION`—
porque su rojo no depende de que exista un fichero, sino de dos hechos que no se escriben: el
`LastRunTime` que Windows guarda de la tarea y un informe que diga que lo lanzó ella. Si bastara
con dejar un fichero en su sitio, la promesa se aprobaría **falsificando la evidencia**.

Así que su prueba por mutación está aquí, y es mejor que la del tablero: `veredicto()` es una
función **pura** —se le entregan el informe, la hora y el último arranque, y no mira el disco—,
así que se le puede pasar el mundo que haga falta sin tocar la máquina.

Los cinco rojos que exigió G, cada uno con su caso:

  · informe ausente          -> `test_rojo_sin_informe`
  · informe viejo            -> `test_rojo_con_informe_viejo`
  · cero tableros            -> `test_rojo_con_cero_tableros_descubiertos`
  · la tarea nunca arrancó   -> `test_rojo_si_la_tarea_no_ha_arrancado_nunca`
  · lanzado a mano           -> `test_rojo_si_lo_lanzo_una_persona`

Y el que hace que los otros signifiquen algo: **`test_verde_cuando_todo_esta_en_su_sitio`**. Un
comprobador que no sabe ponerse verde es tan inútil como uno que no sabe ponerse rojo — parece
severo y en realidad no mide.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
GUION = RAIZ / "scripts" / "ronda_de_tableros.py"
AHORA = datetime(2026, 8, 24, 9, 0, 0)


def _cargar(**entorno):
    """Una instancia FRESCA del lanzador, con el entorno que se le diga.

    Se recarga en vez de reutilizar el módulo porque sus rutas se resuelven al importar: sin esto,
    un test que apunta a un árbol de mentira contaminaría al siguiente.
    """
    previos = {k: os.environ.get(k) for k in entorno}
    os.environ.update({k: str(v) for k, v in entorno.items()})
    try:
        spec = importlib.util.spec_from_file_location("ronda_bajo_prueba", str(GUION))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        for k, v in previos.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


RONDA = _cargar()


def _informe(**cambios) -> dict:
    """Un informe SANO, del que cada test estropea exactamente una cosa.

    Partir de lo sano y romper una pieza es lo que hace que el rojo se pueda atribuir: si cada
    test construyera su propio informe, un rojo podría venir de cualquier parte.
    """
    base = {
        "version": 1,
        "iniciado": (AHORA - timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%S"),
        "terminado": (AHORA - timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S"),
        "lanzador": "tarea-programada",
        "duracion_s": 1800.0,
        # Atados al SUELO real y no a un 7 escrito a mano: el 2026-08-26 entro `jh-ralph` como
        # octavo tablero y estos tres sietes tumbaron ONCE tests a la vez. Un fixture con el
        # numero dentro es otra lista que envejece en silencio.
        "declarados": RONDA.SUELO_TABLEROS,
        "corridos": RONDA.SUELO_TABLEROS,
        "tableros": [{"nombre": "t" + str(i), "estado": "ok", "verdes": 3, "rojos": ["r" + str(i)],
                      "cumplidas": [], "exit": 1, "duracion_s": 10.0, "detalle": "",
                      "verifica": {"exit": 0, "duracion_s": 2.0, "resumen": "3/3 verificados"}}
                     for i in range(RONDA.SUELO_TABLEROS)],
        "huerfanos": [],
        "ausentes": [],
        "nuevos_rojos": {},
        "resueltos": {},
    }
    base.update(cambios)
    return base


ARRANQUE_FRESCO = AHORA - timedelta(minutes=45)


# ── los rojos que G exigió ───────────────────────────────────────────────────────────────────

def test_verde_cuando_todo_esta_en_su_sitio():
    """Sin este, los demás no prueban nada: un comprobador que jamás se pone verde no mide."""
    ok, motivo = RONDA.veredicto(_informe(), AHORA, ARRANQUE_FRESCO)
    assert ok, motivo
    assert str(RONDA.SUELO_TABLEROS) + " tableros" in motivo


def test_rojo_sin_informe():
    ok, motivo = RONDA.veredicto(None, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "no deja evidencia" in motivo


def test_rojo_con_informe_viejo():
    """La ronda es diaria; a las 60 h ya se ha saltado dos, y eso es que ha dejado de correr."""
    viejo = _informe(terminado=(AHORA - timedelta(hours=60)).strftime("%Y-%m-%dT%H:%M:%S"))
    ok, motivo = RONDA.veredicto(viejo, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "hace 60 h" in motivo


def test_verde_con_informe_de_ayer():
    """La ventana tolera UNA ausencia a propósito: un rojo falso al día enseña a ignorar."""
    ayer = _informe(terminado=(AHORA - timedelta(hours=25)).strftime("%Y-%m-%dT%H:%M:%S"))
    ok, _ = RONDA.veredicto(ayer, AHORA, ARRANQUE_FRESCO)
    assert ok


def test_rojo_con_informe_sin_fecha():
    """Un informe que no dice cuándo terminó no es evidencia de nada."""
    ok, motivo = RONDA.veredicto(_informe(terminado=None), AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "cuando termino" in motivo


@pytest.mark.parametrize("corridos", [0, 1, RONDA.SUELO_TABLEROS - 1])
def test_rojo_con_cero_tableros_descubiertos(corridos):
    """**No aprueba en vacío.** Cero tableros no es «todo verde», es «no he mirado nada».

    Es el modo de fallo más caro de un guarda, porque su silencio se lee como buenas noticias, y
    por eso va parametrizado hasta el suelo: uno menos que el suelo tampoco vale.
    """
    flojo = _informe(corridos=corridos, tableros=_informe()["tableros"][:corridos])
    ok, motivo = RONDA.veredicto(flojo, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "solo corrio " + str(corridos) in motivo


def test_rojo_si_la_tarea_no_ha_arrancado_nunca():
    """Registrada no es lo mismo que arrancando — el error exacto de `ollama_chain`."""
    ok, motivo = RONDA.veredicto(_informe(), AHORA, None)
    assert not ok
    assert "NUNCA ha arrancado" in motivo


def test_rojo_si_la_tarea_dejo_de_arrancar():
    ok, motivo = RONDA.veredicto(_informe(), AHORA, AHORA - timedelta(hours=200))
    assert not ok
    assert "ha dejado de correr" in motivo


def test_rojo_si_lo_lanzo_una_persona():
    """Un informe escrito a mano demuestra que el guion funciona, no que la ronda corra sola."""
    ok, motivo = RONDA.veredicto(_informe(lanzador="a mano"), AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "a mano" in motivo


def test_rojo_si_un_tablero_no_se_pudo_leer():
    """Rojos DENTRO de un tablero son el dato que la ronda recoge; un tablero caído es un agujero."""
    roto = _informe()
    roto["tableros"][2]["estado"] = "ilegible"
    ok, motivo = RONDA.veredicto(roto, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "no pudo leer 1 tablero" in motivo


def test_verde_aunque_todos_los_tableros_esten_rojos():
    """Recoger rojos ES su trabajo. Si los rojos la pusieran roja, se confundirían dos hechos."""
    muy_rojo = _informe()
    for t in muy_rojo["tableros"]:
        t["rojos"] = ["a", "b", "c"]
    ok, motivo = RONDA.veredicto(muy_rojo, AHORA, ARRANQUE_FRESCO)
    assert ok, motivo
    # 3 rojos por tablero: el total sale del SUELO, no de un 21 escrito a mano.
    assert str(3 * RONDA.SUELO_TABLEROS) + " rojo(s) recogidos" in motivo


def test_rojo_si_no_llego_a_correr_verifica():
    """`--verifica` es quien vigila a los vigilantes: comprueba que cada comprobador sabe ponerse
    rojo. Tableros corriendo solos con comprobadores que ya no saben fallar son verdes que no
    significan nada, y eso es peor que no tener tablero."""
    sin = _informe()
    sin["tableros"][3]["verifica"] = {"exit": None, "duracion_s": 0.0, "resumen": "se cuelga"}
    ok, motivo = RONDA.veredicto(sin, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "no llego a correr `--verifica`" in motivo


def test_verde_si_verifica_lo_corre_OTRA_tarea():
    """La segunda puerta: si ya hay una tarea programada que ejecuta `--verifica` por su cuenta, la
    ronda no tiene que hacerlo. Está para no atar la promesa a esta implementación concreta."""
    sin = _informe()
    for t in sin["tableros"]:
        t["verifica"] = {"exit": None, "duracion_s": 0.0, "resumen": "no se llego a correr"}
    assert not RONDA.veredicto(sin, AHORA, ARRANQUE_FRESCO)[0]
    ok, _ = RONDA.veredicto(sin, AHORA, ARRANQUE_FRESCO, verifica_por_tarea=True)
    assert ok


def test_que_verifica_FALLE_no_pone_roja_la_promesa():
    """Distinción que costó cinco tareas incerrables el 2026-08-22: un `--verifica` que falla es un
    rojo del tablero AJENO, no una avería de la ronda. Se recoge, se avisa del cambio, y se dice en
    el motivo — pero no bloquea esta promesa."""
    fallando = _informe()
    fallando["tableros"][1]["verifica"] = {"exit": 1, "duracion_s": 3.0, "resumen": "2/3"}
    ok, motivo = RONDA.veredicto(fallando, AHORA, ARRANQUE_FRESCO)
    assert ok, motivo
    assert "--verifica falla en t1" in motivo


def test_la_firma_cambia_cuando_verifica_empieza_a_fallar():
    """Si no entrara en la firma, el día que la prueba por mutación de un tablero se rompa no se
    enteraría nadie: no hay rojo nuevo que contar."""
    antes = RONDA.firma([{"nombre": "t", "estado": "ok", "rojos": ["x"],
                          "verifica": {"exit": 0}}], [], [])
    despues = RONDA.firma([{"nombre": "t", "estado": "ok", "rojos": ["x"],
                            "verifica": {"exit": 1}}], [], [])
    assert antes != despues


def test_rojo_con_un_tablero_huerfano():
    """Un tablero que nadie vigila ni ha declarado deja la ronda incompleta sin que se note."""
    ok, motivo = RONDA.veredicto(_informe(huerfanos=["nuevo-repo"]), AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "nadie vigila" in motivo


def test_rojo_con_un_tablero_declarado_que_desaparecio():
    ok, motivo = RONDA.veredicto(_informe(ausentes=["cn-ralph (cn-ralph)"]), AHORA,
                                 ARRANQUE_FRESCO)
    assert not ok
    assert "ya no estan" in motivo


# ── el censo: el denominador no baja en silencio (LA-RONDA-TIENE-SU-DENOMINADOR-A-MANO) ─────
#
# Hasta el 2026-10-04 el suelo era un `7` escrito a mano. Un tablero que se iba CON aviso y uno
# que se iba SIN él dejaban el mismo rastro: una línea menos en `_TABLEROS` y un número menos en
# el suelo. Estos tests le dan a `censo_en_regla` cada forma del segundo caso por separado.

def _sin(nombre: str) -> tuple:
    """`_TABLEROS` sin el tablero `nombre`: el gesto exacto de dar de baja uno."""
    return tuple(t for t in RONDA._TABLEROS if t[0] != nombre)


_MOTIVO_DE_SOBRA = "un motivo de verdad, con mas de cuarenta caracteres para que absuelva"


def test_el_censo_real_cuadra_y_el_suelo_sale_de_el():
    """El control: sin este, un censo que siempre dijera ROJO pasaría todos los de abajo."""
    ok, motivo = RONDA.censo_en_regla()
    assert ok, motivo
    assert RONDA.SUELO_TABLEROS == len(set(RONDA.CENSO_DE_TABLEROS) - set(RONDA.BAJAS_DE_TABLEROS))
    assert RONDA.SUELO_TABLEROS == len(RONDA._TABLEROS)


def test_un_tablero_que_sale_de_la_ronda_SIN_baja_es_ROJO():
    """El agujero de la ficha: borrar la línea de `_TABLEROS` ya no basta para que se vaya."""
    ok, motivo = RONDA.censo_en_regla(tableros=_sin("jh-ralph"))
    assert not ok
    assert "SALIERON" in motivo and "jh-ralph" in motivo


def test_y_con_su_baja_bien_declarada_es_VERDE_y_el_suelo_baja_con_ella():
    """La salida legítima sigue siendo posible: cuesta una fecha y un motivo, y el suelo la sigue."""
    bajas = dict(RONDA.BAJAS_DE_TABLEROS, **{"jh-ralph": ("2026-10-04", _MOTIVO_DE_SOBRA)})
    ok, motivo = RONDA.censo_en_regla(tableros=_sin("jh-ralph"), bajas=bajas)
    assert ok, motivo
    uno_menos = RONDA.SUELO_TABLEROS - 1
    informe = _informe(corridos=uno_menos, tableros=_informe()["tableros"][:uno_menos])
    ok, motivo = RONDA.veredicto(informe, AHORA, ARRANQUE_FRESCO,
                                 tableros=_sin("jh-ralph"), bajas=bajas)
    assert ok, motivo
    # Y sin la baja, ese mismo informe corto es rojo: el suelo no bajó solo.
    assert not RONDA.veredicto(informe, AHORA, ARRANQUE_FRESCO)[0]


def test_un_tablero_nuevo_sin_censar_es_ROJO():
    ok, motivo = RONDA.censo_en_regla(tableros=RONDA._TABLEROS + (("nuevo", "nuevo", None),))
    assert not ok
    assert "sin censar" in motivo and "nuevo" in motivo


@pytest.mark.parametrize("entrada,dice", [
    (("15-09-2026", _MOTIVO_DE_SOBRA), "no trae fecha"),
    ((None, _MOTIVO_DE_SOBRA), "no trae fecha"),
    (("2026-10-04", "porque si"), "no absuelve"),
    ("2026-10-04", "no trae fecha"),
])
def test_una_baja_mal_declarada_no_absuelve(entrada, dice):
    bajas = dict(RONDA.BAJAS_DE_TABLEROS, **{"jh-ralph": entrada})
    ok, motivo = RONDA.censo_en_regla(tableros=_sin("jh-ralph"), bajas=bajas)
    assert not ok
    assert dice in motivo and "jh-ralph" in motivo


def test_una_baja_de_quien_sigue_en_la_ronda_miente():
    bajas = dict(RONDA.BAJAS_DE_TABLEROS, **{"jh-ralph": ("2026-10-04", _MOTIVO_DE_SOBRA)})
    ok, motivo = RONDA.censo_en_regla(bajas=bajas)
    assert not ok
    assert "SIGUE en la ronda" in motivo


def test_una_baja_de_un_nombre_que_no_esta_en_el_censo_es_errata():
    bajas = dict(RONDA.BAJAS_DE_TABLEROS, **{"jh-raph": ("2026-10-04", _MOTIVO_DE_SOBRA)})
    ok, motivo = RONDA.censo_en_regla(bajas=bajas)
    assert not ok
    assert "no esta en el censo" in motivo


@pytest.mark.parametrize("censo", [(), "capa-normativa", ("capa-normativa", ""),
                                   {"capa-normativa": 1}])
def test_un_censo_que_no_es_una_lista_de_nombres_es_NO_SE_PUDO_MEDIR(censo):
    """Sin censo no hay denominador, y eso no es «no ha bajado nada»."""
    ok, motivo = RONDA.censo_en_regla(censo=censo)
    assert not ok
    assert "no se pudo medir" in motivo


def test_el_censo_que_ENCOGIO_en_su_historial_es_ROJO_aunque_hoy_cuadre():
    """La otra mitad, la que el registro de hoy no puede ver: el tablero se borra de `_TABLEROS`
    Y del censo en el mismo commit. Hoy todo cuadra —por eso sin `historico` sale verde, y el test
    lo exige para que quede dicho—; lo que lo delata es que el nombre sigue en el historial."""
    censo = tuple(n for n in RONDA.CENSO_DE_TABLEROS if n != "jh-ralph")
    sin_mirar = RONDA.censo_en_regla(tableros=_sin("jh-ralph"), censo=censo)
    assert sin_mirar[0], "sin historial no se ve: por eso el comprobador SIEMPRE se lo da"
    ok, motivo = RONDA.censo_en_regla(tableros=_sin("jh-ralph"), censo=censo,
                                      historico=set(RONDA.CENSO_DE_TABLEROS))
    assert not ok
    assert "ENCOGIO" in motivo and "jh-ralph" in motivo


def test_veredicto_es_ROJO_si_el_censo_no_cuadra():
    """Un informe perfecto no salva un denominador roto: el rojo sale por el censo, y lo dice."""
    ok, motivo = RONDA.veredicto(_informe(), AHORA, ARRANQUE_FRESCO, tableros=_sin("jh-ralph"))
    assert not ok
    assert "censo de la ronda no cuadra" in motivo


def test_veredicto_NO_lee_el_suelo_escrito_sino_el_censo():
    """Si alguien vuelve a escribir el suelo a mano, el veredicto no se entera: lo calcula él."""
    m = _cargar()
    m.SUELO_TABLEROS = 3
    corto = _informe(corridos=3, tableros=_informe()["tableros"][:3])
    ok, motivo = m.veredicto(corto, AHORA, ARRANQUE_FRESCO)
    assert not ok
    assert "solo corrio 3" in motivo


# ── el historial del censo: se calibra con un repo de git DE VERDAD ──────────────────────────

def _repo_con_censo(raiz: Path, versiones: list) -> Path:
    """Un repo con un `scripts/ronda_de_tableros.py` que pasa por las `versiones` del censo, un
    commit por versión. Cada versión es el texto de dentro del literal."""
    (raiz / "scripts").mkdir(parents=True, exist_ok=True)
    assert _git("init", "-q", cwd=raiz).returncode == 0
    for i, dentro in enumerate(versiones):
        (raiz / "scripts" / "ronda_de_tableros.py").write_text(
            "X = 1" + chr(10) + chr(10) + "CENSO_DE_TABLEROS = (" + chr(10) + dentro
            + ")" + chr(10) + chr(10) + "BAJAS = {}" + chr(10), encoding="utf-8")
        _git("add", "-A", cwd=raiz)
        hecho = _git("-c", "user.email=t@local", "-c", "user.name=t", "commit", "-qm",
                     "version " + str(i), cwd=raiz)
        assert hecho.returncode == 0, hecho.stderr.decode("utf-8", "replace")
    return raiz


def test_el_historial_ve_un_nombre_BORRADO_del_censo(tmp_path):
    """El caso cuya respuesta se conoce: `b` estuvo y se borró, `d` se añadió, y lo que hay en un
    comentario no es un nombre. Si el lector no devuelve exactamente esto, no hay medida."""
    repo = _repo_con_censo(tmp_path, [
        '    "a",' + chr(10) + '    "b",' + chr(10) + '    "c",' + chr(10),
        '    "a",' + chr(10) + '    "c",' + chr(10),
        '    "a",' + chr(10) + '    "c",' + chr(10) + '    "d",  # no "falso"' + chr(10),
    ])
    nombres, motivo = RONDA.censo_en_el_historial(repo)
    assert motivo is None, motivo
    assert nombres == {"a", "b", "c", "d"}


def test_sin_censo_en_el_historial_es_NO_SE_PUDO_MEDIR(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "ronda_de_tableros.py").write_text("X = 1" + chr(10), encoding="utf-8")
    _git("init", "-q", cwd=tmp_path)
    _git("add", "-A", cwd=tmp_path)
    _git("-c", "user.email=t@local", "-c", "user.name=t", "commit", "-qm", "sin censo", cwd=tmp_path)
    nombres, motivo = RONDA.censo_en_el_historial(tmp_path)
    assert nombres is None and "no encuentra el censo" in motivo


def test_fuera_de_un_repo_es_NO_SE_PUDO_MEDIR(tmp_path):
    nombres, motivo = RONDA.censo_en_el_historial(tmp_path)
    assert nombres is None and motivo


def test_un_clon_SUPERFICIAL_es_NO_SE_PUDO_MEDIR_y_no_un_conjunto(tmp_path):
    """El de la CI: con `--depth 1` el borrado de antes del corte no se ve. Contestar con lo que
    sí se ve sería aprobar por no haber mirado."""
    origen = _repo_con_censo(tmp_path / "origen", [
        '    "a",' + chr(10) + '    "b",' + chr(10),
        '    "a",' + chr(10),
    ])
    hecho = _git("clone", "-q", "--depth", "1", origen.as_uri(), str(tmp_path / "somero"),
                 cwd=tmp_path)
    assert hecho.returncode == 0, hecho.stderr.decode("utf-8", "replace")
    nombres, motivo = RONDA.censo_en_el_historial(tmp_path / "somero")
    assert nombres is None and "superficial" in motivo


def test_el_historial_REAL_del_censo_no_ha_encogido():
    """La mitad de mundo real: el lector, sobre el historial de ESTE repo. Se salta —diciendo
    por qué— en un clon superficial (la CI) y mientras el censo no esté commiteado."""
    import subprocess
    somero = _git("rev-parse", "--is-shallow-repository", cwd=RAIZ)
    if somero.returncode != 0 or somero.stdout.decode().strip() != "false":
        pytest.skip("clon superficial o sin git: el historial no esta entero aqui")
    en_head = subprocess.run(["git", "-C", str(RAIZ), "show", "HEAD:scripts/ronda_de_tableros.py"],
                             capture_output=True, timeout=60)
    if b"CENSO_DE_TABLEROS = (" not in en_head.stdout:
        pytest.skip("el censo aun no esta commiteado: no hay historial que leer")
    nombres, motivo = RONDA.censo_en_el_historial()
    assert motivo is None, motivo
    assert nombres and nombres <= set(RONDA.CENSO_DE_TABLEROS), sorted(
        nombres - set(RONDA.CENSO_DE_TABLEROS))


# ── leer la salida de un tablero: el color viaja en un emoji ─────────────────────────────────

_SALIDA_REAL = (
    "  \U0001F7E2 guardia-de-commit        el pre-commit esta versionado y grita" + chr(10)
    + "  \U0001F534 canario-de-los-hooks     9 hooks sin caso declarado" + chr(10)
    + "  \U0001F534 revista-de-runtimes      cuatro interpretes divergentes" + chr(10)
    + chr(10) + "  1/3 promesas cumplidas." + chr(10))


def test_lee_una_salida_normal():
    r = RONDA.leer_tablero(_SALIDA_REAL)
    assert r["legible"]
    assert r["verdes"] == ["guardia-de-commit"]
    assert r["rojos"] == ["canario-de-los-hooks", "revista-de-runtimes"]


def test_los_emojis_muertos_dan_ILEGIBLE_y_no_cero_rojos():
    """El fallo que la ronda no se puede permitir: contar cero rojos porque el color se perdió.

    En una tubería con codificación de consola (cp1252 aquí), y con el `errors="replace"` que
    todos los tableros se ponen, 🟢 y 🔴 se degradan al MISMO `?`. Sin el contraste contra la
    línea de resumen, esto se leería como «ningún rojo» — la mentira exacta que un guarda no
    puede decir.
    """
    degradada = _SALIDA_REAL.replace("\U0001F7E2", "?").replace("\U0001F534", "?")
    r = RONDA.leer_tablero(degradada)
    assert not r["legible"]
    assert r["rojos"] == []          # y por eso NO se puede confiar en el recuento
    assert "no cuadra" in r["porque"]


def test_una_salida_sin_resumen_es_ILEGIBLE():
    """Sin la línea de resumen no hay con qué contrastar, así que no hay veredicto que dar."""
    r = RONDA.leer_tablero("  \U0001F534 lo-que-sea    algo" + chr(10))
    assert not r["legible"]
    assert "resumen" in r["porque"]


def test_un_tablero_que_revienta_a_medias_es_ILEGIBLE():
    """Si el tablero muere tras imprimir dos líneas, el recuento parcial no cuadra y se dice."""
    a_medias = _SALIDA_REAL.replace("  1/3 promesas cumplidas.", "  1/9 promesas cumplidas.")
    r = RONDA.leer_tablero(a_medias)
    assert not r["legible"]


def test_las_cumplidas_no_se_cuentan_como_promesas():
    """Las ✅ son promesas retiradas: informan, pero no entran en el N/M del tablero."""
    con_cumplida = "  ✅ contexto-propio cumplida el 2026-08-23" + chr(10) + _SALIDA_REAL
    r = RONDA.leer_tablero(con_cumplida)
    assert r["legible"]
    assert r["cumplidas"] == ["contexto-propio"]


# ── un rojo nuevo no se cree a la primera ────────────────────────────────────────────────────
#
# El 2026-08-23, la primera vez que la tarea corrió de verdad, la ronda avisó de cuatro rojos
# nuevos. Al repreguntar por ellos con la máquina tranquila estaban VERDES: los había tumbado la
# carga de correr siete tableros seguidos. Cuatro falsas alarmas en la primera pasada real.

ROJO_EMOJI, VERDE_EMOJI = "\U0001F534", "\U0001F7E2"


def test_lee_los_veredictos_de_una_corrida_por_nombre():
    """Sin línea de resumen: la invariante es un veredicto por cada nombre pedido."""
    salida = ("  " + ROJO_EMOJI + " uno   sigue roja" + chr(10)
              + "  " + VERDE_EMOJI + " dos   ya no" + chr(10))
    assert RONDA.leer_nombrados(salida, ["uno", "dos"]) == {"uno": True, "dos": False}


def test_si_faltan_veredictos_la_salida_NO_es_fiable():
    """Y entonces se conserva la alarma: tragarse un rojo de verdad es más caro que uno de más."""
    salida = "  " + ROJO_EMOJI + " uno   sigue roja" + chr(10)
    assert RONDA.leer_nombrados(salida, ["uno", "dos"]) is None


def test_si_contesta_por_un_nombre_que_no_se_pidio_tampoco_es_fiable():
    salida = ("  " + ROJO_EMOJI + " uno   x" + chr(10) + "  " + VERDE_EMOJI + " otro  y" + chr(10))
    assert RONDA.leer_nombrados(salida, ["uno"]) is None


def _tablero_falso(tmp_path, respuesta: str, codigo: int = 0):
    """Un `scripts/aceptacion.py` de mentira que contesta lo que se le diga."""
    d = tmp_path / "repo" / "scripts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "aceptacion.py").write_text(
        "import sys" + chr(10)
        + "sys.stdout.reconfigure(encoding='utf-8')" + chr(10)
        + "print(" + repr(respuesta) + ")" + chr(10)
        + "sys.exit(" + str(codigo) + ")" + chr(10), encoding="utf-8")
    return {"nombre": "falso", "sub": "repo", "interprete": None, "cwd": tmp_path / "repo"}


def test_el_rojo_que_insiste_se_confirma(tmp_path):
    t = _tablero_falso(tmp_path, "  " + ROJO_EMOJI + " uno   sigue roja")
    confirmados, inestables, jubilados = RONDA.reconfirmar(t, sys.executable, ["uno"])
    assert confirmados == ["uno"]
    assert inestables == []
    assert jubilados == [], "el tablero lo conoce: no es un jubilado"


def test_el_rojo_que_al_repreguntar_esta_verde_NO_se_avisa(tmp_path):
    """El caso medido: `canario-de-los-hooks` rojo bajo carga, verde al preguntarle solo a él."""
    t = _tablero_falso(tmp_path, "  " + VERDE_EMOJI + " uno   estaba verde")
    confirmados, inestables, jubilados = RONDA.reconfirmar(t, sys.executable, ["uno"])
    assert confirmados == []
    assert inestables == ["uno"], "y no se pierde: va al informe como hallazgo"
    assert jubilados == []


def test_si_la_repregunta_no_se_entiende_se_CONSERVA_la_alarma(tmp_path):
    """En la duda se conserva el rojo. Un guarda que se traga alarmas por no saber leer la
    respuesta es peor que uno que da alguna de más."""
    t = _tablero_falso(tmp_path, "aqui no hay veredictos que valgan", codigo=2)
    confirmados, inestables, jubilados = RONDA.reconfirmar(t, sys.executable, ["uno"])
    assert confirmados == ["uno"]
    assert inestables == []
    assert jubilados == [], ("salir 2 sin decir «desconocida: uno» NO es una jubilacion: es una "
                             "averia, y una averia conserva la alarma")


def test_sin_rojos_nuevos_no_se_repregunta_nada(tmp_path):
    """El coste de esto es cero el 99 % de los días, que es lo que lo hace asumible."""
    t = _tablero_falso(tmp_path, "no deberia llamarse", codigo=1)
    assert RONDA.reconfirmar(t, sys.executable, []) == ([], [], [])


# ── lo NUEVO es lo que importa ───────────────────────────────────────────────────────────────

def test_solo_se_denuncia_lo_que_no_estaba_antes():
    previo = {"tableros": [{"nombre": "a", "rojos": ["viejo"]}]}
    ahora = [{"nombre": "a", "rojos": ["viejo", "recien"]}]
    nuevos, resueltos = RONDA.comparar(ahora, previo)
    assert nuevos == {"a": ["recien"]}
    assert resueltos == {}


def test_se_registra_lo_que_se_ha_cerrado():
    previo = {"tableros": [{"nombre": "a", "rojos": ["uno", "dos"]}]}
    nuevos, resueltos = RONDA.comparar([{"nombre": "a", "rojos": ["dos"]}], previo)
    assert nuevos == {}
    assert resueltos == {"a": ["uno"]}


def test_en_la_primera_ronda_todo_rojo_es_nuevo():
    """Y está bien que lo sea: es literalmente la primera vez que alguien mira."""
    nuevos, _ = RONDA.comparar([{"nombre": "a", "rojos": ["x"]}], None)
    assert nuevos == {"a": ["x"]}


def test_un_tablero_que_aparece_por_primera_vez_no_ensucia_el_diff():
    """Sólo sus rojos son nuevos; los del tablero que ya estaba y no cambió, no."""
    previo = {"tableros": [{"nombre": "a", "rojos": ["x"]}]}
    nuevos, _ = RONDA.comparar([{"nombre": "a", "rojos": ["x"]},
                                {"nombre": "b", "rojos": ["y"]}], previo)
    assert nuevos == {"b": ["y"]}


# ── avisar en el CAMBIO, no en cada corrida ──────────────────────────────────────────────────

def test_no_se_reavisa_por_la_misma_causa():
    """La lección de `inv-el-healthcheck-avisa-cada-30`: 19 avisos en 19 corridas por una causa."""
    estado = {"firma": "F", "ts": 1000.0}
    toca, motivo = RONDA.decidir_aviso("F", estado, 1000.0 + 3600)
    assert not toca
    assert "misma causa" in motivo


def test_se_avisa_cuando_la_firma_cambia():
    toca, _ = RONDA.decidir_aviso("G", {"firma": "F", "ts": 1000.0}, 1000.0 + 60)
    assert toca


def test_se_recuerda_una_vez_por_semana_si_el_rojo_se_enquista():
    toca, motivo = RONDA.decidir_aviso("F", {"firma": "F", "ts": 1000.0},
                                       1000.0 + RONDA.RECORDATORIO_S + 1)
    assert toca
    assert "semana" in motivo


def test_se_avisa_la_primera_vez():
    toca, _ = RONDA.decidir_aviso("F", None, 1000.0)
    assert toca


def test_con_pocos_rojos_el_globo_los_dice_por_su_nombre():
    """Lo accionable es el nombre. Un aviso que no dice QUÉ no se puede accionar."""
    texto = RONDA.cuerpo_del_aviso({"eu-ralph": ["poblacion-por-seccion"]}, Path("C:/x"))
    assert "poblacion-por-seccion" in texto
    assert "ULTIMA.md" in texto


def test_con_muchos_rojos_el_globo_NO_intenta_caber():
    """Con 58 rojos la lista se cortaría a mitad de palabra y el aviso quedaría en «fallo sin más»
    —que es literalmente lo que G recordaba de los globos del healthcheck—. Se dan la cuenta y los
    tableros, y el detalle se va a buscar al informe."""
    muchos = {"t" + str(i): ["r1", "r2", "r3"] for i in range(7)}
    texto = RONDA.cuerpo_del_aviso(muchos, Path("C:/x"))
    assert texto.startswith("21 en 7 tablero(s): ")
    assert "ULTIMA.md" in texto
    assert len(texto) < 230, "no cabe en un globo de Windows: " + texto


def test_el_globo_SIEMPRE_dice_donde_esta_el_detalle():
    """El globo desaparece solo; el informe no. Sin la ruta, el aviso muere con el globo."""
    for caso in ({"a": ["x"]}, {"t" + str(i): ["r1", "r2", "r3"] for i in range(7)}):
        assert "ULTIMA.md" in RONDA.cuerpo_del_aviso(caso, Path("C:/x"))


def test_la_firma_lleva_los_NOMBRES_y_no_el_numero_de_rojos():
    """Tres rojos que se cambian por otros tres distintos son un cambio de estado, y contarlos
    no lo vería."""
    a = RONDA.firma([{"nombre": "t", "estado": "ok", "rojos": ["x", "y", "z"]}], [], [])
    b = RONDA.firma([{"nombre": "t", "estado": "ok", "rojos": ["p", "q", "r"]}], [], [])
    assert a != b


def test_un_tablero_caido_cambia_la_firma_aunque_no_tenga_rojos():
    a = RONDA.firma([{"nombre": "t", "estado": "ok", "rojos": []}], [], [])
    b = RONDA.firma([{"nombre": "t", "estado": "caido", "rojos": []}], [], [])
    assert a != b


# ── la lista de tableros no puede envejecer en silencio ──────────────────────────────────────

def _arbol_de_mentira(tmp: Path, subrutas) -> Path:
    for s in subrutas:
        d = tmp / s / "scripts"
        d.mkdir(parents=True, exist_ok=True)
        (d / "aceptacion.py").write_text("# de mentira" + chr(10), encoding="utf-8")
    return tmp


def test_un_tablero_nuevo_sale_denunciado_como_huerfano(tmp_path):
    """El día que nazca un tablero, la lista escrita seguiría diciendo que están todos.

    Por eso además de la lista hay un barrido del disco: el andamio se retira solo.
    """
    raiz = _arbol_de_mentira(tmp_path, [s for _, s, _ in RONDA._TABLEROS] + ["repo-recien-nacido"])
    m = _cargar(RONDA_PROYECTOS=raiz)
    _, ausentes, huerfanos = m.descubrir()
    assert huerfanos == ["repo-recien-nacido"]
    assert ausentes == []


def test_un_tablero_declarado_que_desaparece_sale_como_ausente(tmp_path):
    subrutas = [s for _, s, _ in RONDA._TABLEROS if not s.startswith("jh-ralph")]
    raiz = _arbol_de_mentira(tmp_path, subrutas)
    m = _cargar(RONDA_PROYECTOS=raiz)
    vigilados, ausentes, _ = m.descubrir()
    # Se quita UNO de los declarados, asi que quedan todos menos ese.
    assert len(vigilados) == len(RONDA._TABLEROS) - 1
    assert ausentes == ["jh-ralph (jh-ralph)"]


def test_las_carpetas_excluidas_no_salen_como_huerfanas(tmp_path):
    raiz = _arbol_de_mentira(tmp_path, [s for _, s, _ in RONDA._TABLEROS]
                             + list(RONDA._CARPETAS_NO_VIGILADAS))
    m = _cargar(RONDA_PROYECTOS=raiz)
    _, _, huerfanos = m.descubrir()
    assert huerfanos == []


def _git(*a, cwd):
    import subprocess
    return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, timeout=120)


def test_un_worktree_nuevo_de_un_repo_EXCLUIDO_no_es_huerfano(tmp_path):
    """El caso que costó la primera versión, reproducido con git de verdad.

    La v1 excluía las cuatro carpetas `JobHunter-*` que había en el disco. Ocho minutos después
    nació `JobHunter-herramienta` —otro worktree del mismo repo, con su tablero dentro— y la
    ronda lo denunció. Un repo con ramas de trabajo habría generado un rojo falso por rama.

    Por eso la exclusión es por REPO, y por eso esto monta un repo real con un worktree real: la
    identidad la contesta git, no el parecido de los nombres.
    """
    principal = _arbol_de_mentira(tmp_path, ["JobHunter"]) / "JobHunter"
    assert _git("init", "-q", cwd=principal).returncode == 0
    _git("add", "-A", cwd=principal)
    _git("-c", "user.email=t@local", "-c", "user.name=t", "commit", "-qm", "base", cwd=principal)
    hecho = _git("worktree", "add", "-q", "-b", "rama-nueva",
                 str(tmp_path / "JobHunter-rama-nueva"), cwd=principal)
    assert hecho.returncode == 0, hecho.stderr.decode("utf-8", "replace")
    assert (tmp_path / "JobHunter-rama-nueva" / "scripts" / "aceptacion.py").exists()

    m = _cargar(RONDA_PROYECTOS=tmp_path)
    assert m.repo_de(tmp_path / "JobHunter-rama-nueva") == "JobHunter"
    _, _, huerfanos = m.descubrir()
    assert huerfanos == [], ("un worktree de un repo excluido no es un tablero nuevo: "
                            + ", ".join(huerfanos))


def test_una_carpeta_sin_git_se_identifica_por_su_nombre(tmp_path):
    """Degradar hacia el lado seguro: sin git, la identidad es la carpeta y el desconocido sale
    denunciado en vez de colarse por una exclusión que no le tocaba."""
    raiz = _arbol_de_mentira(tmp_path, ["JobHunter-pero-sin-git"])
    m = _cargar(RONDA_PROYECTOS=raiz)
    assert m.repo_de(raiz / "JobHunter-pero-sin-git") == "JobHunter-pero-sin-git"
    _, _, huerfanos = m.descubrir()
    assert huerfanos == ["JobHunter-pero-sin-git"]


def test_una_raiz_vacia_no_descubre_nada(tmp_path):
    """Y entonces `main` aborta con != 0 en vez de escribir un informe de cero tableros."""
    m = _cargar(RONDA_PROYECTOS=tmp_path, RONDA_INFORMES=tmp_path / "sin-usar")
    vigilados, _, _ = m.descubrir()
    assert vigilados == []
    assert m.main([]) != 0
    assert not (tmp_path / "sin-usar").exists(), "no puede dejar informe de una ronda que no hubo"


@pytest.mark.maquina
def test_los_excluidos_declarados_existen_de_verdad():
    """Una exclusión a algo que ya no está no protege nada, y despista a quien la lea.

    Mismo contrato que `_ROTOS_DECLARADOS` en `test_inv_ejecutan_de_verdad`: la excepción se
    entera de que sobra.
    """
    en_disco = RONDA.tableros_en_disco(RONDA.RAIZ_PROYECTOS)
    carpetas = {RONDA._clave(d) for d in en_disco}
    repos = {RONDA.repo_de(RONDA.RAIZ_PROYECTOS / d) for d in en_disco}
    fantasmas = sorted((set(RONDA._CARPETAS_NO_VIGILADAS) - carpetas)
                       | (set(RONDA._REPOS_NO_VIGILADOS) - repos))
    assert not fantasmas, "excluidos que ya no tienen tablero en el disco: " + ", ".join(fantasmas)


@pytest.mark.maquina
def test_los_siete_declarados_estan_en_esta_maquina():
    """La lista dice lo que creemos que hay; esto lo contrasta con lo que hay."""
    vigilados, ausentes, huerfanos = RONDA.descubrir()
    assert ausentes == [], "declarados y no encontrados: " + ", ".join(ausentes)
    assert huerfanos == [], ("tableros sin declarar ni excluir: " + ", ".join(huerfanos)
                            + ". Decidir si entran en la ronda o van a _NO_VIGILADOS con su motivo")
    assert len(vigilados) == RONDA.SUELO_TABLEROS


def test_cada_tablero_declarado_tiene_interprete_utilizable():
    """Un venv borrado convierte un tablero en «caído» todas las noches; mejor cazarlo aquí."""
    vigilados, _, _ = RONDA.descubrir()
    malos = [t["nombre"] + ": " + (m or "") for t in vigilados
             for _, m in [RONDA._interprete_de(t)] if m]
    assert not malos, "; ".join(malos)


# ── la ronda entera, con siete tableros de mentira ───────────────────────────────────────────
#
# Los tests de arriba prueban las piezas. Éstos prueban el PEGAMENTO, que es donde estaba el
# fallo real: `reconfirmar()` funcionaba y aun así habría que enchufarlo bien a `main()`.

_FALSO = '''import sys
sys.stdout.reconfigure(encoding="utf-8")
ROJOS = {rojos!r}
VERDES = ["ok1", "ok2"]
args = [a for a in sys.argv[1:]]
if "--verifica" in args:
    print("  2/2 verificados por mutacion (0 declarados no mutables).")
    sys.exit(0)
if args:
    # Corrida por NOMBRE: sin linea de resumen, como el tablero de verdad.
    for n in args:
        print("  " + ("\\U0001F534" if n in {siguen_rojos!r} else "\\U0001F7E2") + " " + n + " x")
    sys.exit(0)
for n in VERDES:
    print("  \\U0001F7E2 " + n + " bien")
for n in ROJOS:
    print("  \\U0001F534 " + n + " mal")
print()
print("  %d/%d promesas cumplidas." % (len(VERDES), len(VERDES) + len(ROJOS)))
sys.exit(1 if ROJOS else 0)
'''


def _siete_falsos(tmp_path, rojos, siguen_rojos):
    """Los siete tableros declarados, de mentira, contestando lo que se les diga."""
    for _, sub, _ in RONDA._TABLEROS:
        d = tmp_path / sub / "scripts"
        d.mkdir(parents=True, exist_ok=True)
        (d / "aceptacion.py").write_text(
            _FALSO.format(rojos=rojos, siguen_rojos=siguen_rojos), encoding="utf-8")
    return tmp_path


def _ronda_de_mentira(tmp_path, rojos, siguen_rojos):
    """Dos pasadas seguidas: una de referencia con todo verde, y la que importa.

    Se hacen las dos de verdad, en vez de fabricar el informe anterior a mano, porque así se
    ejercita también el fichero de estado del aviso — que es la mitad de la regla de «avisar solo
    en el cambio» y la que no se ve en una sola pasada.
    """
    raiz, informes = tmp_path / "arbol", tmp_path / "informes"
    _siete_falsos(raiz, [], [])
    m = _cargar(RONDA_PROYECTOS=raiz, RONDA_INFORMES=informes)
    # El intérprete declarado de tres tableros es su venv, que en un árbol de mentira no existe.
    # Qué intérprete le toca a cada uno lo cubre `test_cada_tablero_declarado_tiene_interprete...`.
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda titulo, cuerpo: True
    assert m.main([]) == 0

    _siete_falsos(raiz, rojos, siguen_rojos)
    avisos = []
    m._toast = lambda titulo, cuerpo: avisos.append((titulo, cuerpo)) or True
    codigo = m.main([])
    return codigo, json.loads((informes / "ultima.json").read_text(encoding="utf-8")), avisos


def test_la_ronda_entera_confirma_un_rojo_nuevo_y_avisa(tmp_path):
    """Camino completo: TODOS los tableros, aparece un rojo, se repregunta, insiste, se avisa."""
    codigo, informe, avisos = _ronda_de_mentira(
        tmp_path, rojos=["nuevo"], siguen_rojos=["nuevo"])
    assert codigo == 0, "que haya rojos no es un fallo de la ronda"
    assert informe["corridos"] == len(RONDA._TABLEROS)
    assert informe["nuevos_rojos"] == {n: ["nuevo"] for n, _, _ in RONDA._TABLEROS}
    assert not informe["inestables"]
    assert len(avisos) == 1 and "ROJO(S) NUEVO(S)" in avisos[0][0]


def test_la_ronda_entera_NO_avisa_de_un_rojo_que_no_se_reconfirma(tmp_path):
    """El fallo medido el 2026-08-23: cuatro rojos nuevos que al repreguntar estaban verdes.

    El tablero falso dice ROJO en la pasada completa y VERDE cuando se le pregunta por ese nombre
    — exactamente lo que hizo `canario-de-los-hooks` bajo carga.

    ⚠️ Y se exige `avisos == []`, no «un aviso distinto». La primera versión de esto dejaba el rojo
    inestable dentro de la lista del tablero: no salía como «rojo nuevo», pero cambiaba la FIRMA y
    el globo saltaba igual con otro título. La falsa alarma volvía por la puerta de atrás.
    """
    codigo, informe, avisos = _ronda_de_mentira(tmp_path, rojos=["flaky"], siguen_rojos=[])
    assert codigo == 0
    assert informe["nuevos_rojos"] == {}, "no se avisa de lo que no se reconfirma"
    assert informe["inestables"] == {n: ["flaky"] for n, _, _ in RONDA._TABLEROS}, \
        "pero no se pierde: va al informe como hallazgo"
    assert all(not t["rojos"] for t in informe["tableros"]), \
        "sale de la lista de rojos, o cambiaria la firma y el globo saltaria igual"
    assert avisos == [], "y no se molesta a nadie"


def test_un_rojo_inestable_tampoco_se_lee_como_RESUELTO_manana(tmp_path):
    """El segundo aviso falso: si hoy cuenta como rojo y mañana desaparece, mañana sale «se cerró»."""
    _, informe, _ = _ronda_de_mentira(tmp_path, rojos=["flaky"], siguen_rojos=[])
    assert informe["resueltos"] == {}


def test_un_cierre_tampoco_se_cree_a_la_primera(tmp_path):
    """La puerta de salida, que es la mitad que faltaba.

    Un comprobador que parpadea produce un globo falso en cada vuelta completa: aparece (se
    reconfirma y se calla), y al desaparecer sale como «se cerró» — y eso SÍ avisa. Así que un rojo
    que desaparece se repregunta igual que uno que aparece.

    Aquí el tablero falso deja de listar `parpadea` en la pasada completa, pero contesta ROJO
    cuando se le pregunta por él: no estaba cerrado.
    """
    raiz, informes = tmp_path / "arbol", tmp_path / "informes"
    _siete_falsos(raiz, ["parpadea"], ["parpadea"])
    m = _cargar(RONDA_PROYECTOS=raiz, RONDA_INFORMES=informes)
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda t, c: True
    m.main([])                                    # queda `parpadea` como rojo conocido

    _siete_falsos(raiz, [], ["parpadea"])         # desaparece de la lista, pero sigue rojo a solas
    avisos = []
    m._toast = lambda t, c: avisos.append((t, c)) or True
    m.main([])
    informe = json.loads((informes / "ultima.json").read_text(encoding="utf-8"))

    assert informe["resueltos"] == {}, "no se celebra un cierre que la repregunta desmiente"
    assert all("parpadea" in t["rojos"] for t in informe["tableros"]), "vuelve a la lista"
    assert avisos == [], "y no se molesta a nadie"


def test_un_cierre_de_verdad_SI_se_registra(tmp_path):
    """El control. Sin él, bastaría con no celebrar nunca ningún cierre para pasar el de arriba."""
    raiz, informes = tmp_path / "arbol", tmp_path / "informes"
    _siete_falsos(raiz, ["cerrada"], ["cerrada"])
    m = _cargar(RONDA_PROYECTOS=raiz, RONDA_INFORMES=informes)
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda t, c: True
    m.main([])

    _siete_falsos(raiz, [], [])                   # cerrada de verdad: verde también a solas
    m.main([])
    informe = json.loads((informes / "ultima.json").read_text(encoding="utf-8"))
    assert informe["resueltos"] == {n: ["cerrada"] for n, _, _ in RONDA._TABLEROS}
    assert not informe["inestables"]


def test_el_informe_legible_nombra_los_inestables(tmp_path):
    """Si no salen en ULTIMA.md, un comprobador que parpadea no lo descubre nadie."""
    _, informe, _ = _ronda_de_mentira(tmp_path, rojos=["flaky"], siguen_rojos=[])
    texto = RONDA._md(informe)
    assert "al repreguntar estaban verdes" in texto
    assert "flaky" in texto


# ── el aviso que sobrevive al globo ──────────────────────────────────────────────────────────
#
# G contestó «lo miro mañana» a un aviso de las 22:40. La ronda de la mañana encaja con eso, pero
# su globo dura diez segundos: si no está delante a las 08:35, el aviso muere. `AVISO.txt` es el
# canal que no se le escapa — lo imprime `session_start.py` al abrir cualquier sesión.

def test_sin_nada_que_hacer_el_aviso_esta_VACIO():
    """La mitad del diseño. Un aviso que sale todos los días es decorado en una semana, y entonces
    el día que diga algo tampoco se lee. El silencio es lo que hace que hablar signifique algo."""
    assert RONDA.aviso_para_la_sesion(_informe()) == ""


def test_los_rojos_nuevos_salen_con_nombre_y_ruta():
    con_nuevos = _informe(nuevos_rojos={"eu-ralph": ["poblacion-por-seccion"]})
    texto = RONDA.aviso_para_la_sesion(con_nuevos)
    assert "1 rojo(s) NUEVO(S)" in texto
    assert "poblacion-por-seccion" in texto
    assert "ULTIMA.md" in texto


def test_un_tablero_que_no_se_pudo_leer_tambien_habla():
    """Es peor que un rojo: un tablero sin leer no es «verde», es «no lo sabemos»."""
    roto = _informe()
    roto["tableros"][0]["estado"] = "caido"
    assert "no pudo mirarlo todo" in RONDA.aviso_para_la_sesion(roto)


def test_un_huerfano_habla_aunque_todo_lo_demas_este_bien():
    assert "sin vigilar: repo-nuevo" in RONDA.aviso_para_la_sesion(
        _informe(huerfanos=["repo-nuevo"]))


def test_los_inestables_se_dicen_como_lo_que_son():
    """No como un rojo: como un comprobador roto, que es un trabajo distinto."""
    texto = RONDA.aviso_para_la_sesion(_informe(inestables={"capa-normativa": ["canario"]}))
    assert "cambian de color segun la carga" in texto
    assert "no es un rojo, es un comprobador roto" in texto


def test_el_aviso_se_escribe_SIEMPRE_aunque_sea_vacio(tmp_path):
    """Si no se reescribiera, el fichero de ayer seguiría diciendo lo de ayer — y un aviso que no
    se apaga al resolverse enseña a ignorar los avisos."""
    _, _, _ = _ronda_de_mentira(tmp_path, rojos=["nuevo"], siguen_rojos=["nuevo"])
    aviso = tmp_path / "informes" / "AVISO.txt"
    assert aviso.exists() and "nuevo" in aviso.read_text(encoding="utf-8")
    # segunda pasada, ya sin rojos: el aviso tiene que quedarse mudo
    _siete_falsos(tmp_path / "arbol", [], [])
    m = _cargar(RONDA_PROYECTOS=tmp_path / "arbol", RONDA_INFORMES=tmp_path / "informes")
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda t, c: True
    m.main([])
    assert aviso.read_text(encoding="utf-8") == "", "el aviso de ayer no puede sobrevivir a hoy"


# ── una sola promesa, no dos ─────────────────────────────────────────────────────────────────

def test_la_ronda_NO_añade_una_promesa_propia_al_tablero():
    """La ronda es la IMPLEMENTACIÓN de `tableros-corren-solos`, no una promesa aparte.

    Se comprueba porque estuvo a punto de haber dos. El 2026-08-23, dos sesiones en paralelo
    atacaron el mismo objetivo: una escribió la promesa a las 18:57 y la otra el lanzador. Dos
    promesas para un mismo mecanismo en el mismo tablero se contradicen en cuanto una se toca, y
    la segunda que llega tiene que integrarse, no acumularse.
    """
    spec = importlib.util.spec_from_file_location("tablero_bajo_prueba",
                                                  str(RAIZ / "scripts" / "aceptacion.py"))
    tablero = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tablero)
    assert "tableros-corren-solos" in tablero.COMPROBADORES
    duplicadas = [n for n in tablero.COMPROBADORES if "ronda" in n]
    assert not duplicadas, ("la ronda no lleva promesa propia; su promesa es "
                            "`tableros-corren-solos`: " + ", ".join(duplicadas))


# ── un nombre que el tablero YA NO CONOCE ────────────────────────────────────────────────────
#
# MEDIDO el 2026-09-02. El aviso decía «22 comprobadores cambian de color según la carga». Se
# preguntó a los 22 a solas, dos veces cada uno: **cambian de color CERO.** Lo que había eran 5
# nombres que su tablero no conoce, y `reconfirmar()` pidiendo el lote entero en una llamada:
# `aceptacion.py` se para en el primero que no conoce (exit 2, sin veredictos), `leer_nombrados`
# devuelve `None`, y con `None` se devolvían TODOS los nombres en el primer hueco — que en la
# rama de `resueltos` es `aun_rojos`. Uno envenenaba a diez.
#
# Cuadraba exacto: 1 + 10 + 11 = 22, un desconocido como mínimo por lote, y el único tablero con
# el lote limpio fue el único cuyo `resueltos` sobrevivió.
#
# Y se realimentaba sola —de 16 a 22 en una tarde— porque los `aun_rojos` se reescribían en
# `ficha["rojos"]`: al día siguiente volvían a «resolverse» y a envenenar el lote otra vez.
#
# De dónde salen esos nombres, y las dos causas se van a repetir: jubilar bien un comprobador
# (`aae4054` retiró dos a propósito) y que nazca en un árbol y no en el otro
# (`sabotaje-del-cableado` está en `cn-ralph` y no en `capa-normativa`).

_FALSO_JUBILA = '''import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
JUBILADOS = {jubilados!r}
ROJOS = {rojos!r}
VERDES = ["ok1", "ok2"]
args = [a for a in sys.argv[1:]]
if args:
    # Se comporta como el tablero de verdad: recorre los nombres EN ORDEN y en cuanto encuentra
    # uno que no conoce lo dice por stderr y sale 2, dejando el resto sin contestar.
    for n in args:
        if n in JUBILADOS:
            print("desconocida: " + n + ". Conocidas: ok1, ok2", file=sys.stderr)
            sys.exit(2)
        print("  " + ("\\U0001F534" if n in {siguen_rojos!r} else "\\U0001F7E2") + " " + n + " x")
    sys.exit(0)
for n in VERDES:
    print("  \\U0001F7E2 " + n + " bien")
for n in ROJOS:
    print("  \\U0001F534 " + n + " mal")
print()
print("  %d/%d promesas cumplidas." % (len(VERDES), len(VERDES) + len(ROJOS)))
sys.exit(1 if ROJOS else 0)
'''


def _tablero_que_jubila(tmp_path, jubilados, rojos=(), siguen_rojos=()):
    d = tmp_path / "repo" / "scripts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "aceptacion.py").write_text(
        _FALSO_JUBILA.format(jubilados=list(jubilados), rojos=list(rojos),
                             siguen_rojos=list(siguen_rojos)), encoding="utf-8")
    return {"nombre": "falso", "sub": "repo", "interprete": None, "cwd": tmp_path / "repo"}


def _siete_que_jubilan(tmp_path, rojos, siguen_rojos, jubilados=()):
    for _, sub, _ in RONDA._TABLEROS:
        d = tmp_path / sub / "scripts"
        d.mkdir(parents=True, exist_ok=True)
        (d / "aceptacion.py").write_text(
            _FALSO_JUBILA.format(jubilados=list(jubilados), rojos=list(rojos),
                                 siguen_rojos=list(siguen_rojos)), encoding="utf-8")
    return tmp_path


def test_un_JUBILADO_no_arrastra_al_resto_del_lote(tmp_path):
    """El test de la regresión, y el que fallaba antes del arreglo.

    Con el código viejo esto devolvía `(["rojo", "jubilado", "verde"], [])`: los tres en el
    primer hueco, porque el lote entero se quedaba sin leer. Ahora cada nombre trae su veredicto.
    """
    t = _tablero_que_jubila(tmp_path, jubilados=["jubilado"], siguen_rojos=["rojo"])
    confirmados, inestables, jubilados = RONDA.reconfirmar(
        t, sys.executable, ["rojo", "jubilado", "verde"])
    assert confirmados == ["rojo"], "el rojo de verdad se conserva"
    assert inestables == ["verde"], "y el que estaba verde se detecta, aunque vaya detrás del malo"
    assert jubilados == ["jubilado"]


def test_el_jubilado_no_tapa_a_los_que_van_DETRAS(tmp_path):
    """El acoplamiento era de orden: el tablero se para en el primero que no conoce.

    Poniéndolo el PRIMERO del lote, con el código viejo los dos siguientes no llegaban a
    contestar nunca. Es el caso peor, no el cómodo.
    """
    t = _tablero_que_jubila(tmp_path, jubilados=["jubilado"], siguen_rojos=["rojo"])
    confirmados, inestables, jubilados = RONDA.reconfirmar(
        t, sys.executable, ["jubilado", "rojo", "verde"])
    assert confirmados == ["rojo"] and inestables == ["verde"] and jubilados == ["jubilado"]


def _tablero_que_escupe_por_stderr(tmp_path, texto_err, codigo=2):
    """Un tablero de pega que escribe por STDERR, que es donde `aceptacion.py` dice «desconocida».

    ⚠️ Existe porque mi primera version de la anti-sniff uso `_tablero_falso`, que imprime por
    STDOUT — asi que el stderr llegaba vacio, el detector no podia encontrar nada, y el test
    pasaba sin ejercitar lo que decia ejercitar. Lo cazo la mutacion «el detector se conforma con
    que la palabra aparezca», que sobrevivio. Un test que no puede fallar no es un test.
    """
    d = tmp_path / "repo" / "scripts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "aceptacion.py").write_text(
        "import sys" + chr(10)
        + "sys.stderr.reconfigure(encoding='utf-8')" + chr(10)
        + "print(" + repr(texto_err) + ", file=sys.stderr)" + chr(10)
        + "sys.exit(" + str(codigo) + ")" + chr(10), encoding="utf-8")
    return {"nombre": "falso", "sub": "repo", "interprete": None, "cwd": tmp_path / "repo"}


def test_una_AVERIA_no_se_lee_como_jubilacion(tmp_path):
    """La otra dirección, y la que impide que esto se coma rojos buenos.

    El tablero sale 2 y dice «desconocida» por stderr, pero de OTRO nombre. Preguntando por `uno`,
    eso NO es una jubilación de `uno`: es una avería, y una avería conserva la alarma. Un
    `"desconocida" in err` diría que sí — es el instrumento casando una mención que no habla de
    lo que se le está preguntando.
    """
    t = _tablero_que_escupe_por_stderr(tmp_path, "desconocida: OTRO. Conocidas: ok1, ok2")
    confirmados, inestables, jubilados = RONDA.reconfirmar(t, sys.executable, ["uno"])
    assert confirmados == ["uno"], "en la duda se conserva la alarma"
    assert jubilados == [], "la palabra estaba, pero no hablaba de `uno`"


def test_y_cuando_SI_habla_de_el_si_es_una_jubilacion(tmp_path):
    """El control del de arriba: si sólo exigiéramos que NO detecte, un detector muerto pasaría."""
    t = _tablero_que_escupe_por_stderr(tmp_path, "desconocida: uno. Conocidas: ok1, ok2")
    confirmados, inestables, jubilados = RONDA.reconfirmar(t, sys.executable, ["uno"])
    assert jubilados == ["uno"] and confirmados == []


def test_un_JUBILADO_no_vuelve_a_la_lista_de_rojos(tmp_path):
    """El arreglo entero, de punta a punta: lo que cortaba la realimentación.

    Un comprobador rojo ayer que hoy ya no existe. `comparar()` lo lee como «resuelto» y se le
    repregunta. Antes acababa reescrito en `ficha["rojos"]`, así que mañana volvía a estar en
    «los rojos de antes» y el ciclo no terminaba nunca.
    """
    raiz, informes = tmp_path / "arbol", tmp_path / "informes"
    _siete_que_jubilan(raiz, ["jubilado"], ["jubilado"])
    m = _cargar(RONDA_PROYECTOS=raiz, RONDA_INFORMES=informes)
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda t, c: True
    m.main([])                                     # queda `jubilado` como rojo conocido

    _siete_que_jubilan(raiz, [], [], jubilados=["jubilado"])   # se retira del tablero
    avisos = []
    m._toast = lambda t, c: avisos.append((t, c)) or True
    m.main([])
    informe = json.loads((informes / "ultima.json").read_text(encoding="utf-8"))

    assert informe["jubilados"] == {n: ["jubilado"] for n, _, _ in RONDA._TABLEROS}, \
        "se dice una vez, en su propio apartado"
    assert all("jubilado" not in t["rojos"] for t in informe["tableros"]), \
        "y NO vuelve a la lista de rojos: eso es lo que realimentaba el ciclo"
    assert informe["resueltos"] == {}, "tampoco es un cierre: no se ha resuelto, ha dejado de existir"
    assert not informe["inestables"], "ni un comprobador roto: el roto era el que preguntaba"
    # ⚠️ Mi primera version de este test exigia `avisos == []` y estaba MAL: los siete tableros
    # pasan de un rojo a cero, y eso ES un cambio de estado — callarlo seria el fallo contrario.
    # Lo que hay que exigir es que el globo DIGA por que salta: sin la mencion, salia «0 rojos,
    # se cerraron 0», cierto y vacio, que es como se aprende a ignorar un aviso.
    assert len(avisos) == 1, "un cambio de estado se anuncia una vez"
    assert "ya no existen en su tablero" in avisos[0][1], (
        "el globo salta sin explicar por que: " + avisos[0][1])


def test_los_jubilados_se_dicen_en_el_informe_y_en_el_aviso():
    """Si no salieran, retirar un comprobador por error sería indistinguible de retirarlo bien."""
    con = _informe()
    con["jubilados"] = {"cn-ralph": ["sabotaje-del-cableado"]}
    md = RONDA._md(con)
    assert "sabotaje-del-cableado" in md
    assert "NO es que se hayan resuelto" in md, (
        "el nombre sin su explicacion se lee como un rojo mas; y sin exigirla, quitar el "
        "encabezado sobrevive a la mutacion — sobrevivio")
    aviso = RONDA.aviso_para_la_sesion(con)
    assert "ya no existen en su tablero" in aviso
    assert "sabotaje-del-cableado" in aviso


def test_sin_jubilados_ni_el_informe_ni_el_aviso_los_mencionan():
    """El silencio es lo que hace que hablar signifique algo. Sin esta dirección, un apartado
    que sale siempre es decorado en una semana."""
    assert "ya no existen en su tablero" not in RONDA.aviso_para_la_sesion(_informe())
    assert "Desaparecieron de su tablero" not in RONDA._md(_informe())


# ── la ronda que muere a medias (2026-10-21 y 2026-10-22: dos muertes con 0xC000013A) ──────────

class _Muerte(BaseException):
    """Lo que hace una señal de consola: no es un Exception, nadie la atrapa por el camino."""


def test_la_ronda_que_muere_a_medias_deja_lo_medido_y_la_siguiente_lo_dice(tmp_path):
    """El caso feo entero, con tableros de verdad: muere en el tercero, y la siguiente lo cuenta.

    Hasta el 2026-10-22 una muerte a medias no dejaba NADA: ese día murió con cuatro tableros
    terminados (1 h 10 min) y el último informe siguió siendo el del 20-oct.
    """
    raiz, informes = tmp_path / "arbol", tmp_path / "informes"
    _siete_falsos(raiz, ["uno"], ["uno"])
    m = _cargar(RONDA_PROYECTOS=raiz, RONDA_INFORMES=informes)
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda titulo, cuerpo: True
    de_verdad, llamadas = m.correr_tablero, []

    def muere_en_el_tercero(t):
        llamadas.append(t["nombre"])
        if len(llamadas) == 3:
            raise _Muerte()
        return de_verdad(t)

    m.correr_tablero = muere_en_el_tercero
    with pytest.raises(_Muerte):
        m.main([])
    a_medias = json.loads((informes / m.EN_CURSO).read_text(encoding="utf-8"))
    assert a_medias["parcial"] is True
    assert [t["nombre"] for t in a_medias["tableros"]] == llamadas[:2], \
        "lo que se midió antes de morir tiene que estar guardado"
    assert all(t["rojos"] == ["uno"] for t in a_medias["tableros"])
    assert not (informes / "ultima.json").exists(), "una ronda a medias no es una ronda"

    m.correr_tablero = de_verdad
    assert m.main([]) == 0
    assert not (informes / m.EN_CURSO).exists(), "la ronda que acaba bien no deja el de a medias"
    interrumpidas = list(informes.glob("interrumpida-*.json"))
    assert len(interrumpidas) == 1, "lo que midió la muerta se guarda, no se pisa"
    informe = json.loads((informes / "ultima.json").read_text(encoding="utf-8"))
    previa = informe["interrumpida_anterior"]
    assert previa["terminados"] == llamadas[:2]
    assert previa["fichero"] == interrumpidas[0].name
    assert "murió a medias" in m._md(informe)


def test_una_ronda_entera_no_dice_que_la_anterior_muriera(tmp_path):
    """La otra dirección: sin muerte, ni fichero de a medias ni frase. Un aviso que sale siempre
    no avisa de nada."""
    codigo, informe, _ = _ronda_de_mentira(tmp_path, rojos=[], siguen_rojos=[])
    assert codigo == 0
    assert informe["interrumpida_anterior"] is None and informe["senales"] == []
    assert not (tmp_path / "informes" / RONDA.EN_CURSO).exists()
    assert not list((tmp_path / "informes").glob("interrumpida-*.json"))
    assert "murió a medias" not in RONDA._md(informe)
    assert "señal de consola" not in RONDA._md(informe)


@pytest.mark.skipif(os.name != "nt", reason="los eventos de consola son de Windows")
@pytest.mark.parametrize("aguanta", [True, False])
def test_el_oyente_apunta_cada_senal_y_solo_aguanta_las_que_puede(aguanta):
    """Se registra un oyente DE VERDAD en Windows y se le llama con cada evento.

    Programada (aguanta=True): Ctrl+C y Ctrl+Break se apuntan y se tragan, la ronda sigue. A mano
    no se tragan: el Ctrl+C de una persona la para. Los de cierre nunca, porque Windows mata
    igual. Y TODOS se apuntan, que es lo que faltaba: la ronda moría muda.
    """
    import ctypes
    apuntadas = []
    oyente = RONDA.escuchar_senales(apuntadas.append, aguanta=aguanta)
    assert oyente is not None, "Windows no aceptó el oyente: la ronda seguiría muriendo muda"
    try:
        assert [oyente(e) for e in (0, 1, 2, 5, 6)] == [aguanta, aguanta, False, False, False]
    finally:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(oyente, False)
    assert apuntadas == ["CTRL_C", "CTRL_BREAK", "CTRL_CLOSE", "CTRL_LOGOFF", "CTRL_SHUTDOWN"]


_DICE_SU_CONSOLA = '''
import ctypes, os
lista = (ctypes.c_uint32 * 64)()
n = ctypes.windll.kernel32.GetConsoleProcessList(lista, 64)
print("COMPARTE" if os.getppid() in list(lista[:n]) else "PROPIA")
'''


@pytest.mark.skipif(os.name != "nt", reason="las consolas compartidas son de Windows")
def test_cada_tablero_corre_en_su_propia_consola(tmp_path):
    """Mitad de mundo real: un hijo de verdad mira con quién comparte consola.

    Una señal de consola llega a todos los procesos de esa consola; con los tableros dentro de la
    de la ronda, una sola señal se llevaba a los dos. El control (sin la bandera) prueba que el
    instrumento VE el compartir: si este pytest no tiene consola, no hay nada que probar y se dice.
    """
    import ctypes
    import subprocess
    if not ctypes.windll.kernel32.GetConsoleWindow():
        pytest.skip("este pytest corre sin consola: no se puede ver si un hijo la compartiría")
    guion = tmp_path / "consola.py"
    guion.write_text(_DICE_SU_CONSOLA, encoding="utf-8")

    def corre(flags):
        return subprocess.run([sys.executable, str(guion)], capture_output=True, text=True,
                              timeout=60, creationflags=flags).stdout.strip()

    assert corre(0) == "COMPARTE", "el control falla: el instrumento no ve el compartir"
    assert corre(RONDA._CONSOLA_PROPIA) == "PROPIA"


def test_las_tres_llamadas_a_un_tablero_usan_su_propia_consola(tmp_path, monkeypatch):
    """Que la bandera exista no basta: tiene que llegar a las TRES llamadas que arrancan un
    tablero (la pasada, el `--verifica` y la repregunta). Una que se la deje es la puerta por la
    que la señal vuelve a matar."""
    m = _cargar()
    vistas = []

    class _Hecho:
        returncode, stdout, stderr = 0, b"", b""

    def run(cmd, **kw):
        vistas.append((cmd[-1], kw.get("creationflags")))
        return _Hecho()

    monkeypatch.setattr(m.subprocess, "run", run)
    t = {"nombre": "x", "sub": "x", "cwd": tmp_path, "interprete": None}
    m._interprete_de = lambda t: (sys.executable, None)
    m.correr_tablero(t)
    m._repreguntar_uno(t, sys.executable, "algo")
    assert [c for c, _ in vistas] == ["scripts/aceptacion.py", "--verifica", "algo"]
    assert all(f == m._CONSOLA_PROPIA for _, f in vistas), vistas


def test_el_id_de_ronda_solo_va_a_la_pasada_completa(tmp_path, monkeypatch):
    """Con `RONDA_ID` un tablero puede medir el mundo UNA vez por ronda y reutilizarlo en el siguiente árbol. Por
    eso tiene que llegar a la pasada completa y a NADA más: la repregunta existe para volver a medir un rojo nuevo
    (si leyera lo guardado, confirmaría un rojo que parpadea), y el `--verifica` ataca, no lee el mundo. Y uno
    HEREDADO de quien lance la ronda no puede colarse en ninguna de las tres."""
    m = _cargar()
    vistas = []

    class _Hecho:
        returncode, stdout, stderr = 0, b"", b""

    def run(cmd, **kw):
        vistas.append((cmd[-1], (kw.get("env") or {}).get("RONDA_ID")))
        return _Hecho()

    monkeypatch.setattr(m.subprocess, "run", run)
    monkeypatch.setenv("RONDA_ID", "heredado")
    t = {"nombre": "x", "sub": "x", "cwd": tmp_path, "interprete": None}
    m._interprete_de = lambda t: (sys.executable, None)
    m.ID_DE_RONDA = None
    m.correr_tablero(t)
    m.ID_DE_RONDA = "R-esta"
    m.correr_tablero(t)
    m._repreguntar_uno(t, sys.executable, "algo")
    assert vistas == [("scripts/aceptacion.py", None), ("--verifica", None),
                      ("scripts/aceptacion.py", "R-esta"), ("--verifica", None), ("algo", None)], vistas


def test_cada_ronda_tiene_su_id(tmp_path):
    """Dos rondas no pueden compartir id, o la segunda reutilizaría lo que midió la primera. Y se prueba con las dos
    arrancando en el MISMO segundo: si no, la hora sola ya las distinguiría y una parte única rota pasaría."""
    _ronda_de_mentira(tmp_path / "a", rojos=[], siguen_rojos=[])
    m = _cargar(RONDA_PROYECTOS=tmp_path / "a" / "arbol", RONDA_INFORMES=tmp_path / "a" / "informes")
    m._TABLEROS = tuple((n, sub, None) for n, sub, _ in RONDA._TABLEROS)
    m._toast = lambda titulo, cuerpo: True
    fija = datetime(2026, 10, 22, 8, 30, 0)

    class _Reloj(datetime):
        @classmethod
        def now(cls, tz=None):
            return fija

    m.datetime = _Reloj
    vistos = []
    de_verdad = m.correr_tablero
    m.correr_tablero = lambda t: vistos.append(m.ID_DE_RONDA) or de_verdad(t)
    m.main([])
    primero = vistos[0]
    m.main([])
    assert primero and vistos[-1] and vistos[-1] != primero
    assert len(set(vistos)) == 2, "dentro de una ronda el id no cambia; entre rondas, si"
