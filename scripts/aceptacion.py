"""Comprobadores de ACEPTACIÓN de las promesas abiertas de capa-normativa.

## Por qué existe (2026-08-20)

Se midieron 28 parejas de checkpoints consecutivos en los dos repos que más se trabajan: el
`PRÓXIMO PASO EXACTO` de uno se recogió en el siguiente el 46 % / 60 % de las veces. Y al
intentar automatizar «¿se hizo lo prometido?» fallaron CINCO instrumentos seguidos, todos por
lo mismo: preguntaban por el SIGNIFICADO de un texto.

**La regla:** una aceptación fiable pregunta por la EXISTENCIA de un artefacto nombrado o por
el EXIT CODE de un comando. Nunca por el significado de un texto. Y nace ROJA: si ya pasa el
día que se escribe, no obliga a nada.

    python scripts/aceptacion.py              # el tablero
    python scripts/aceptacion.py --verifica   # mutación: cada comprobador tiene que cambiar de color

Sin este fichero, el Stop hook `promesa_gate.py` FALLA ABIERTO en este proyecto: no puede
comprobar nada, así que deja pasar cualquier `PRÓXIMO PASO` en prosa. Existir ya es la mitad
del valor — el gate deja de fallar abierto
aquí aunque hoy no haya ninguna promesa abierta.

Su ultimo checkpoint (2026-08-17) dice literalmente «la linea de la capa normativa esta
sana y puede esperar», asi que aqui no hay promesas caducadas de codigo. La unica
entrada es una DECISION pendiente sobre su propia cadena de checkpoints.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

#: Donde viven los repos hermanos. Se DERIVA de `Path.home()` en vez de escribirse: este repo es
#: publico, y una ruta con el nombre de usuario dentro no es solo un dato personal — es codigo que
#: solo funciona en una maquina. La variable de entorno esta para los tests y para quien tenga los
#: repos en otro sitio.
RAIZ_PROYECTOS = Path(os.environ.get("PROYECTOS_RAIZ") or Path.home() / "proyectos")
_P = RAIZ_PROYECTOS.as_posix()
_H = Path.home().as_posix()

#: Override de la ruta del REGISTRO, para poder apuntar la sonda a un fichero de pega.
#:
#: Va a `None` y se resuelve PEREZOSAMENTE dentro de la sonda, no aqui: `_carpeta_de_proyectos()`
#: llama a `_checkout_principal()`, que corre git, y evaluarlo al importar costaria esa llamada en
#: cada test que cargue el tablero — que son muchos. Asi el comportamiento en produccion es
#: exactamente el de antes, y el test puede apuntar a otro sitio sin romper el sistema para hacerlo.
REGISTRO = None

CONTEXTO = RAIZ_PROYECTOS / "Contexto" / "capa-normativa"
CONFIG_RAG = RAIZ_PROYECTOS / "mcp_smart_context" / "projects_config.yaml"
CORE = RAIZ / "docs/CN_REFERENCIA_CORE.md"
DECISION = RAIZ / "docs/decisiones/CONTEXTO_PROPIO.md"


def _checkout_principal() -> Path:
    """El arbol donde vive el `.git` de verdad. Desde el propio checkout principal, `RAIZ`.

    Vive aparte porque hace falta para DOS cosas opuestas:

      · SUBIR a la carpeta que contiene los repos (`_carpeta_de_proyectos`), donde estan los
        ficheros que no son de ningun arbol en particular;
      · BAJAR de vuelta al arbol propio una ruta de configuracion que nombra al principal
        (`_en_el_arbol_propio`), que es justo lo contrario.

    Se le pregunta a GIT por `--git-common-dir`, que desde CUALQUIER worktree apunta al `.git`
    del checkout principal, y su padre es ese checkout. Se pregunta en vez de escribir la ruta
    porque una ruta a mano es justo lo que caza `sondas_miran_su_arbol()`, y porque deducirla
    del nombre de la carpeta ya fallo antes (`cn-ralph` y `capa-normativa` son el mismo repo y
    no se parecen en nada).

    Si git no contesta quedan dos redes, en este orden: la FORMA del propio worktree
    —`<repo>/.claude/worktrees/<x>`—, que es el caso que se rompia; y `RAIZ` a secas, o sea
    suponer que no hay worktree, que es lo que habia antes de todo esto. El camino de
    emergencia no puede dejar esto peor de como estaba.
    """
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(RAIZ), "rev-parse",
                            "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode == 0 and r.stdout.strip():
            return Path(r.stdout.strip()).parent          # <repo>/.git → <repo>
    except Exception:
        pass
    padre, abuelo = RAIZ.parent, RAIZ.parent.parent
    if padre.name == "worktrees" and abuelo.name == ".claude":
        return abuelo.parent                              # <repo>/.claude/worktrees/<x> → <repo>
    return RAIZ


def _carpeta_de_proyectos() -> Path:
    """La carpeta que CONTIENE los repos —`.../proyectos`—, se corra desde donde se corra.

    Aqui habia tres `RAIZ.parent`, y solo eran verdad desde el checkout principal. Desde un
    worktree —`capa-normativa/.claude/worktrees/<x>`— `RAIZ.parent` es `.../worktrees`, donde no
    hay ni `REGISTRO.md` ni `.claude/hooks/`, asi que las dos sondas que la usaban caian por su
    rama de «no existe el fichero».

    ⚠️ Medido el 2026-08-23: la MISMA sonda, el MISMO commit, VERDE desde el checkout principal
    y ROJA desde el worktree de al lado. Ese rojo no hablaba de la promesa, hablaba de DONDE SE
    CORRIO — la misma familia que el `GIT_DIR` que secuestro a los detectores y que el `-1/-1`
    de `--verifica`: el instrumento tumbando la medida. Y es el peor sabor de ese fallo, porque
    el bucle autonomo lee el rojo como «el trabajo no vale» y deshace trabajo correcto.

    El padre del checkout principal, que es quien sabe donde esta ese checkout desde cualquier
    arbol. Cuando `_checkout_principal()` cae en su ultima red y devuelve `RAIZ`, esto devuelve
    `RAIZ.parent`: exactamente lo que habia antes, ni mejor ni peor.
    """
    return _checkout_principal().parent


def _en_el_arbol_propio(ruta: str) -> Path:
    """Baja al arbol que se esta juzgando una ruta de configuracion que nombra a otro.

    ⚠️ `core.hooksPath` es configuracion COMPARTIDA: vive en el `.git` comun, asi que los N
    worktrees leen el mismo valor, y hoy ese valor es la ruta ABSOLUTA al checkout principal
    (`<raiz-de-proyectos>/capa-normativa/hooks`). Una sonda que la use tal cual no es que
    se equivoque a veces: solo puede acertar en 1 de los N arboles, por construccion.

    Y ahi esta el fallo de `SONDAS_ATADAS_A_OTRO_ARBOL` en su forma mas silenciosa. El agente
    añade su `hooks/pre-commit` en su copia, la sonda abre la del vecino, no lo encuentra, dice
    ROJO, y el bucle deshace trabajo correcto.

    Antes esto ni siquiera producia un rojo legible: `RAIZ / ruta` se traga la absoluta entera
    —esa es la regla de `pathlib`, no un descuido de quien la escribio—, y entonces el
    `hook.relative_to(RAIZ)` de `guardia_de_commit` LANZABA `ValueError` porque el hook ya no
    colgaba de `RAIZ`. Medido el 2026-08-23: desde un worktree esa sonda no medía nada, reventaba.

    Se reancla. Si la ruta cuelga del checkout principal se le quita ese prefijo y se cuelga de
    `RAIZ`; una ruta relativa se cuelga de `RAIZ` directamente. Y si NO cuelga del principal
    —una carpeta de hooks de verdad fuera del repo— se respeta tal cual: eso es una decision de
    quien configuro el repo, no un error de punteria, y reanclarla seria inventarse un sitio.
    """
    p = Path(ruta)
    if not p.is_absolute():
        return RAIZ / p
    try:
        return RAIZ / p.relative_to(_checkout_principal())
    except ValueError:
        return p


# `contexto_propio()` vivia aqui. Retirada el 2026-08-23 al cumplirse (ver CUMPLIDAS):
# mientras siguio en el tablero salia VERDE y no obligaba a nada.


# `canario_completo()` vivia aqui. Retirada el 2026-08-23 al cumplirse (ver CUMPLIDAS):
# los cuatro detectores del vigilante ya tienen caso rojo y el canario los ve saltar.
# Su relevo es `canario-de-los-hooks`, que hace lo mismo con los diez hooks del sistema.


#: Los defectos que la caza adversarial del 2026-08-21 encontro y su esceptico verifico. Cada
#: uno llego YA con su aceptacion: un nodo de pytest que hoy NO EXISTE (pytest sale 4) y que
#: solo pasara cuando el defecto este cerrado. En 8 de los 28 el esceptico TUMBO la aceptacion
#: del cazador y escribio una mejor — ese segundo trabajo es la mitad del valor de la tanda.
_BUGS = {
    "bug-git-como-subcadena-apaga": ("tests/test_secretos.py::test_ROJO_un_secreto_en_github_workflows_SI_se_caza",
        "`.git` como subcadena apaga TODO `.github/`: los workflows versionados nunca se escanean"),
    "bug-versionados-descarta-en-silencio": ("tests/test_versionados.py::test_ROJO_un_nombre_no_ASCII_no_se_pierde",
        "`versionados()` descarta en silencio los nombres que git CITA (no-ASCII): un fichero real deja de escanearse"),
    "bug-emit-check-grita-deriva": ("tests/test_emision.py::test_el_check_NO_falla_por_COMO_SE_ESCRIBA_la_ruta",
        "`emit --check` grita DERIVA por cómo se ESCRIBIÓ la ruta, no por lo que cambió"),
    "bug-el-pip-install-del": ("tests/test_empaquetado.py::test_el_pip_install_del_README_fija_la_version_PUBLICADA",
        "El `pip install` del README fija v0.16.1 — la versión SIN el arreglo de «escanea cero y dice limpio»"),
    "bug-el-barrido-dice-4": ("tests/test_vigilante.py::test_el_barrido_no_CUENTA_los_detectores_que_OMITE",
        "El barrido dice «4 detector(es)» habiendo corrido 3: omite `preguntas` en silencio"),
    "bug-init-reparte-un-expires": ("tests/test_arranque.py::test_lo_generado_CARGA_tambien_dentro_de_tres_anios",
        "`init` reparte un `expires: '2027-12-31'` cableado: a partir de esa fecha genera un registro que NO carga"),
    "bug-el-usage-del-vigilante": ("tests/test_empaquetado.py::test_el_usage_NOMBRA_un_comando_que_EXISTE",
        "El `usage:` del vigilante nombra `capa-normativa vigilante`, un comando que no existe"),
    "bug-una-rama-sin-la": ("tests/test_registry.py::test_rama_sin_when_se_rechaza_como_when_vacio",
        "Una rama SIN la clave `when` esquiva las tres guardas de solape: con dos, gana la última del fichero"),
    "bug-un-operador-de-comparacion": ("tests/test_registry.py::test_operador_de_comparacion_mal_escrito_no_carga",
        "Un operador de comparación mal escrito (`=>65`) se acepta como igualdad literal y crea una rama MUERTA que cae al comodí"),
    "bug-branch-note-se-parsea": ("tests/test_registry.py::test_resolve_entrega_la_note_de_la_rama_que_contesto",
        "`Branch.note` se parsea, se valida y se guarda, pero `resolve()` no lo entrega: 60 ramas del inquilino real no llegan a "),
    "bug-emit-pierde-el-provenance": ("tests/test_emision.py::test_una_constante_sin_respaldo_emite_note_Y_provenance",
        "`emit` pierde el `provenance_note` cuando la constante también tiene `note`: 3 de las 116 constantes reales salen sin de"),
    "bug-check-sale-con-1": ("tests/test_emision.py::test_check_no_falla_por_como_se_escribe_la_ruta",
        "`--check` sale con 1 gritando «DERIVA» por cómo se escribió la ruta en la línea de órdenes, no por deriva real"),
}


def _fabrica_bug(nombre: str, nodo: str, resumen: str):
    """Fabrica el comprobador de UN defecto: correr su nodo de pytest y leer el exit code.

    No opina sobre el contenido del test. Pregunta por un EXIT CODE, que es la regla.

    ⚠️ Distingue el rojo POR AUSENCIA del rojo POR FALLO, y no es cosmetico: pytest sale 4
    cuando no encuentra el nodo y 1 cuando el test existe y falla. Los dos son "rojo", pero solo
    el segundo significa que alguien escribio el test. Si el tablero no los separa, un test mal
    nombrado se lee como trabajo pendiente para siempre.
    """
    def comprobador():
        import subprocess
        import sys as _s
        try:
            r = subprocess.run([_s.executable, "-m", "pytest", nodo, "-q",
                                "-p", "no:cacheprovider"],
                               capture_output=True, timeout=900, cwd=str(RAIZ))
        except subprocess.TimeoutExpired:
            return False, "el test se cuelga (>15 min)"
        if r.returncode == 0:
            return True, "cerrado: " + resumen
        if r.returncode == 4:
            return False, "sin escribir: " + resumen
        sal = r.stdout.decode("utf-8", "replace").strip().splitlines()
        ultima = next((l for l in reversed(sal) if l.strip()), "")
        return False, "el test existe y FALLA (el defecto sigue): " + ultima[:90]
    comprobador.__name__ = nombre.replace("-", "_")
    return comprobador


# HALLAZGOS DEL INVENTARIO DEL ARNES (2026-08-22).
#
# Un fan-out clasifico 45 piezas de andamiaje (hooks, scripts, skills, el RAG) como vivo,
# muerto, usado-mal o desaprovechado, y un ESCEPTICO independiente verifico cada veredicto
# buscando activamente la prueba de lo contrario — porque aqui el error caro no es dejar un
# muerto sin detectar, es declarar MUERTO algo VIVO y que alguien lo retire.
#
# Cada entrada trae el COMANDO de aceptacion que escribio el esceptico, y se comprobo
# EJECUTANDOLO que los 17 nacen ROJOS. Un comprobador verde el dia que se escribe no obliga a
# nada; los que salian 0 se descartaron en vez de encolarse.
_INV = {
    # LA PROMESA DE G, 2026-08-25: «para que tenemos healthcheck si los tableros funcionan mejor».
    # Nace al ver que el tablero se ataca a si mismo con `--verifica` y `healthcheck.py` no: un
    # check suyo que no sepa dispararse se ve igual que uno que pasa. La aceptacion NO exige una
    # conclusion concreta —«se queda como esta» es una respuesta legitima, porque los 30 min y el
    # encolado automatico el tablero hoy no los hace— sino que el veredicto EXISTA y nombre a cada
    # uno de los nueve checks, que son los que quedarian huerfanos si el healthcheck se retirase.
    # Se lanza con el interprete del propio tablero: ni el venv de otro repo ni `python` del PATH.
    # Comando reescrito el 2026-08-23. El anterior hacia `cd <ruta absoluta al arbol
    # principal> && ... && ! ...`: dos fallos a la vez. La ruta absoluta hacia que desde un
    # worktree se juzgara el arbol de al lado, y el `!` lo expande cmd.exe y rompe el
    # comando antes de medir nada. Las dos mitades de la comprobacion viven ahora dentro
    # de `revista_runtimes.py --autoprueba`, que no depende de la sintaxis del shell.
    'inv-revista-de-runtimes-quien-corre': ('python scripts/aceptacion.py revista-de-runtimes',
        'construir: Revista de runtimes «quien-corre-que» — manifiesto interprete->paquete->version ejecutable'),
    'inv-test-hechos-que-caducan-barre': ('`' + _P + '/mcp_smart_context/venv/Scripts/python.exe -c "import sys;sys.path.insert(0,r\'' + _P + '/mcp_smart_context/tests\');import test_hechos_que_caducan as t;sys.exit(0 if t._dir_muerto(\'Contexto/no_existe_xyz/\') and not t._dir_muerto(\'Contexto/capa-normativa/\') else 1)"`   (HOY ROJO: `_dir_muerto` no existe, AttributeError. No lo aprueba un stub constante: tiene que decir True para la carpeta inexistente Y False para una que existe desde ayer, o sea mirar el disco. Nace roja aunque hoy no haya ningun puntero-a-carpeta muerto en el arbol, porque interroga al detector, no a la cosecha.)',
        'exprimir: test_hechos_que_caducan — barre rutas muertas y versiones falsas pero se le escapan las afirmaciones de existe'),
    # Comando reescrito el 2026-08-23: el anterior citaba `--verifica guardia-de-commit`,
    # que sobre un comprobador no-mutable salia 0 SIEMPRE (aceptacion verde para siempre),
    # y ademas por ruta absoluta al arbol principal. La forma directa dice la verdad.
    'inv-capa-normativa-es-el-unico': ('python scripts/aceptacion.py guardia-de-commit',
        'arreglar: capa-normativa es el unico repo sin pre-commit — y es el que ALOJA al vigilante'),
    # Ruta reanclada el 2026-08-23: la variante CANARIO citaba
    # `python <raiz-de-proyectos>/capa-normativa/scripts/aceptacion.py --verifica ...`, o
    # sea el tablero DEL CHECKOUT PRINCIPAL. Desde un worktree eso es un arbol hermano, y
    # `sondas-miran-su-arbol` la acusaba por ello aunque el comando ni llegue a ejecutarse hoy
    # (la cadena empieza por prosa, asi que `_solo_el_comando` la deja entera): la acusacion es
    # correcta igual, porque el dia que se ejecute apuntara fuera. Relativa resuelve contra
    # `cwd=RAIZ`, que es el arbol que se esta juzgando.
    'inv-audit-settings-source-sh-no': ('`python -c"import json,os,sys; t=json.dumps(json.load(open(r\'' + _H + '/.claude/settings.json\',encoding=\'utf-8\'))); sys.exit(1 if (\'audit_settings_source\' in t or os.path.exists(r\'' + _H + '/.claude/hooks/audit_settings_source.sh\')) else 0)"` — RETIRADO el 2026-08-24, por decision de G y con el motivo medido: el guarda preguntaba por la AUTORIA (commits de otro email en los ultimos 7 dias) y no por el CONTENIDO, asi que trabajando solo NO PODIA dispararse nunca. Este comprobador deja de pedir trabajo y pasa a vigilar que no vuelva: ROJO si el fichero reaparece o si vuelve a registrarse en settings.json. La defensa REAL no es un detector: el agujero (CVE-2025-59536) se cierra en el nivel 1 con `allowManagedHooksOnly` en managed-settings.json, que ningun repo puede pisar porque es una clave managed-only. Verificado en la doc de la v2.1.239. Esta encolado con su investigacion: mudar 18 hooks (10 de usuario + 8 de proyecto, estos con guarda para que solo actuen en su repo) es trabajo propio, no un ajuste.',
        'retirar: audit_settings_source.sh — no puede avisar nunca, por dos motivos independientes'),
    # Comando reescrito el 2026-08-23. El anterior era PROSA con el comando citado dentro,
    # asi que el shell nunca lo ejecutaba y el tablero traducia ese fallo a «pendiente».
    # Y citaba `--verifica <nombre>`, que sobre un comprobador no-mutable sale 0 SIEMPRE:
    # habria sido una aceptacion verde para siempre. Se comprobo caducando una entrada a
    # proposito — el comprobador se ponia rojo y `--verifica` seguia diciendo 0.
    'inv-autohealth-monitor-py-con-guion': ('python scripts/aceptacion.py registro-sin-caducados',
        'retirar: autohealth-monitor.py (con guion) — fichero de hook que no registra nadie'),
    'inv-registro-md-session-start-sh': ('`python scripts/aceptaciones/censo_de_guardianes.py` — CUMPLIDA el 2026-08-24: los 45 guardianes vivos tienen ficha con su tipo y con lo que se rompe si mueren. Deja de pedir trabajo y pasa a VIGILAR que siga completa: ENUMERA de las cuatro fuentes vivas (hooks de ~/.claude/settings.json y de cada repo, repos con pre-commit, tareas del Programador cuya accion nombra un script tuyo, y los tableros que ejecuta la ronda) y se pone ROJA en cuanto aparezca uno sin describir. Instala una tarea nueva y salta sola. El umbral de 40 caracteres en el «Si muere» es lo que impide aprobar en vacio: una cabecera sola cumpliria la letra sin decir ninguna consecuencia.',
        'vigilar: el censo de guardianes sigue completo — 45 vivos, 45 descritos'),
    # Ruta reanclada el 2026-08-23. Esta si se ejecutaba: la cadena empieza por comilla, asi que
    # `_solo_el_comando` la desnudaba y corria de verdad
    # `python <raiz-de-proyectos>/capa-normativa/scripts/aceptacion.py ...` — el tablero del
    # arbol de al lado. Un agente encerrado en su worktree añadia ahi `canario-de-los-hooks` y
    # esta aceptacion seguia roja para siempre, porque preguntaba en la copia que el no podia tocar.
    'inv-canario-py-aceptacion-py-verifica': ('`python scripts/aceptacion.py canario-de-los-hooks` — hoy ROJA: el nombre no existe en COMPROBADORES, el tablero imprime `desconocida:` y sale 2. Solo pasa cuando exista un comprobador que, para CADA una de las 10 entradas de hook de ~/.claude/settings.json, le entregue por stdin una carga envenenada conocida y exija que el hook grite (exit≠0 o mensaje de bloqueo), y que LANCE — no que salte en silencio — ante cualquier hook sin caso, replicando el contrato de CASOS. Un stub que devuelva True no la aprueba: `python scripts/aceptacion.py --verifica` la tumba con «no estaba ROJO de partida». Acción gemela y verificable: `canario-completo` debe desaparecer del tablero (hoy sale 0, medido).',
        'exprimir: canario.py + aceptacion.py --verifica — la prueba por mutación existe y cubre 4 detectores de ~29 guardianes'),
    'inv-capa-normativa-declarado-en-el': ('`python scripts/aceptaciones/proyectos_habilitados_indexados.py` — mide el INDICE en vez de contar lineas de log. La anterior contaba lineas «Watching:» del context_watcher_master y exigia tantas como proyectos habilitados; medido el 2026-08-23, ese proxy se habia despegado de la cosa: el proceso del watcher NO corre y su ultimo log es del 18-ago, quien mantiene el indice hoy es la tarea ContextWatcher-Reindex (corrio a las 14:00, exit 0), el almacen vectorial se escribio a las 17:18 de hoy, y capa_normativa SI esta indexado (61 documentos; una busqueda real devuelve fragmentos de su PROGRESS y su PENDIENTES). Unas lineas de log se pueden emitir sin indexar nada; esto no.',
        'arreglar: capa_normativa declarado en el YAML pero fuera del vigilante'),
    'inv-capa-normativa-sin-pre-commit': ('python scripts/aceptacion.py guardia-de-commit', 'arreglar: capa-normativa sin pre-commit — el repo que fabrica el vigilante es el único sin él'),
}


def _solo_el_comando(bruto: str) -> str:
    """El comando de dentro de las comillas de markdown, si las lleva.

    Medido el 2026-08-23: nueve aceptaciones estaban escritas como `python x.py` seguido de
    la explicacion. El shell recibe eso tal cual y cmd.exe contesta que `python no se reconoce;
    el tablero lee el exit != 0 y lo traduce a «pendiente». O sea que decia que faltaba trabajo
    cuando el comando NO HABIA LLEGADO A ARRANCAR, y la tarea era incerrable.

    SOLO se desnuda lo que empieza por comilla. Hubo una version que ademas recortaba la prosa
    de detras y buscaba comillas en medio: produjo TRES falsos verdes, porque adivinar que trozo
    de una cadena es el comando falla justo hacia el lado que este arnes existe para impedir.
    """
    t = str(bruto).strip()
    if not t.startswith('`'):
        return t
    # Se corta en la SIGUIENTE comilla, no en la ultima: detras viene la explicacion, que suele
    # traer mas comillas, y cortar por la ultima se tragaria la prosa entera.
    fin = t.find('`', 1)
    return t[1:fin].strip() if fin > 1 else t


#: Los TRES colores que un comprobador puede devolver, y el contrato entero en un sitio.
#:
#: Hasta el 2026-08-30 solo habia dos: `tuple[bool, str]`. Y entonces «no he podido mirar» no
#: tenia donde ir. Como aqui esta prohibido aprobar en vacio, se veia obligado a decir ROJO — y
#: eso mete en la misma casilla dos frases que no se parecen en nada:
#:
#:     «he mirado y esta mal»   vs   «no he podido mirar»
#:
#: MEDIDO ese dia: 10 comprobadores de la familia mcp salian rojos durante la ronda y verdes al
#: repreguntarles a solas. No mentian sobre su promesa: mentian sobre haber podido medirla. Y el
#: «repreguntar» de `ronda_de_tableros.py` existe SOLO para tapar esto — es un parche a una
#: casilla que faltaba, y ademas solo repregunta a los rojos NUEVOS: uno que lleve semanas rojo
#: por no poder medirse se queda rojo para siempre sin que nadie lo sepa.
#:
#: La casilla nueva NO es un descanso, y esto es lo que la hace legitima: un MUDO suelto es
#: normal (la maquina iba ahogada), pero un MUDO que INSISTE tiene que acabar en ROJO — no por
#: la promesa que vigila, sino por el vigilante: uno que nunca consigue medir esta muerto aunque
#: jamas haya dicho una mentira. Eso lo cuenta la ronda, que es quien ve varias corridas.
#:
#: Compatible hacia atras a proposito: True/False significan lo mismo que siempre y None es
#: opcional. Un comprobador que no lo use no se entera de que esto ha cambiado.
VERDE, ROJO, MUDO = chr(0x1F7E2), chr(0x1F534), chr(0x26AA)


def _fabrica_inv(nombre, comando, resumen):
    """Corre el comando de aceptacion del inventario y lee su EXIT CODE.

    No opina sobre nada: pregunta por un exit code, que es la regla. El comando lo escribio el
    esceptico que verifico el hallazgo, no quien va a hacer el trabajo — esa separacion es lo
    que impide aprobar ablandando la prueba.
    """
    comando = _solo_el_comando(comando)

    def comprobador():
        import subprocess
        try:
            r = subprocess.run(comando, shell=True, capture_output=True,
                               timeout=900, cwd=str(RAIZ))
        except subprocess.TimeoutExpired:
            return False, 'la comprobacion se cuelga (>15 min)'
        if r.returncode == 0:
            return True, 'hecho: ' + resumen[:110]
        return False, 'pendiente: ' + resumen[:110]
    comprobador.__name__ = nombre.replace('-', '_')
    return comprobador


def sondas_miran_su_arbol() -> tuple[bool, str]:
    """Ninguna sonda de ESTE tablero puede juzgar un worktree hermano.

    Es la guarda que faltaba, y su historia dice por qué hace falta: el 2026-08-22 tres sondas
    de `ponerse_wenorro` —escritas justamente para cazar fallos de aislamiento— llevaban la ruta
    al checkout principal ESCRITA A MANO. El agente arreglaba su copia, ellas abrian la de al
    lado, decian ROJO, y el bucle destruia el trabajo correcto. Sin sintoma: por la manana el
    registro decia lo mismo que si el agente no hubiera hecho nada.

    ⚠️ Observa en vez de leer el fuente, y ahi esta el valor. Un lint que busque rutas escritas
    no ve las tres formas que ya han ocurrido en estos repos: `GIT_DIR` secuestrando a los
    detectores (commit d216e5e), un paquete instalado y viejo tapando al fuente, y una ruta
    relativa resuelta contra el directorio equivocado. En las tres, el fuente esta limpio.

    Se excluye a si misma, obviamente: ejecutarse bajo su propia vigilancia no termina.
    """
    # El FUENTE manda sobre lo instalado, y no es precaucion teorica: sin esta linea el
    # comprobador reventaba con ModuleNotFoundError porque `capa_normativa` resolvia al paquete
    # INSTALADO, que no tiene `arbol_propio`. Anoche paso desapercibido porque se corrio con
    # PYTHONPATH=src a mano; el bucle no hace eso.
    #
    # Es exactamente el fallo numero 2 del docstring de este modulo —un paquete instalado y viejo
    # tapando al fuente— cometido por la guarda escrita para cazarlo.
    import sys
    fuente = str(RAIZ / "src")
    if fuente not in sys.path:
        sys.path.insert(0, fuente)
    for mod in [k for k in list(sys.modules) if k.startswith("capa_normativa")]:
        del sys.modules[mod]
    from capa_normativa.vigilante.arbol_propio import revisar_arbol_propio
    otras = {n: f for n, f in COMPROBADORES.items() if n != "sondas-miran-su-arbol"}
    hallazgos = revisar_arbol_propio(otras, RAIZ)
    if hallazgos:
        return False, (str(len(hallazgos)) + " sonda(s) juzgan otro arbol: "
                       + ", ".join(h.fichero for h in hallazgos))
    return True, "las " + str(len(otras)) + " sondas miran su propio arbol"


#: Promesas RETIRADAS por cumplidas. No viven en COMPROBADORES: una promesa cumplida sale VERDE,
#: y una promesa verde no obliga a nada — es el defecto que se arreglo aqui mismo el 2026-08-20,
#: cuando el gate eran 256 tests que ya pasaban antes de empezar. Se conservan para que quien cite
#: el nombre viejo lea «cumplida el X» y no «desconocida», que es un error y se lee como averia.
def registro_sin_caducados() -> tuple[bool, str]:
    """Ninguna entrada de REGISTRO.md puede estar vencida y sin aplicar su propia regla.

    El REGISTRO se dio a si mismo esta norma en su primera linea: «llegada la fecha de CADUCA, o
    hay SEÑAL DE USO, o la cosa se quita». Una norma que solo esta escrita es una intencion; esto
    la convierte en un exit code.

    ⚠️ Lo importante de este comprobador es que **se pone rojo el solo**. No hace falta que nadie
    se acuerde de revisarlo: se apoya en la fecha de hoy, asi que la proxima vez que algo caduque
    saltara sin que nadie lo toque. Es la diferencia entre una guarda y un recordatorio.

    Y no se puede aprobar escribiendo: solo pasa RETIRANDO lo caducado o renovando su fecha con
    una señal de uso de verdad, que es exactamente lo que la norma pide.
    """
    import datetime
    import re
    reg = REGISTRO or (_carpeta_de_proyectos() / "REGISTRO.md")
    if not reg.exists():
        return False, "no existe " + str(reg) + ": la norma no puede hacerse cumplir sin registro"
    hoy = datetime.date.today()
    vencidas, ilegibles = [], []
    bloque, titulo = [], None
    def cerrar(titulo, bloque):
        # Una CADUCA que no se puede leer no puede vencer NUNCA, y eso era silencio hasta el 2026-10-11
        # (CADUCA-CON-BARRAS-NUNCA-VENCE): una fecha que no casaba `YYYY-MM-DD` (`31/08/2026`) hacia `return`, y
        # una imposible (`2026-02-30`) reventaba el comprobador entero. «No se pudo leer la fecha» no es «no ha
        # vencido»: es rojo, salvo que la entrada ya este RETIRADA. Una cabecera SIN `CADUCA:` sigue sin
        # acusarse: no es una entrada con fecha (test_una_entrada_SIN_campo_CADUCA_no_se_inventa_un_vencimiento).
        if not titulo:
            return
        texto = chr(10).join(bloque)
        estado = re.search(r"ESTADO:\s*(.+)", texto)
        retirada = "RETIRADO" in (estado.group(1) if estado else "").upper()
        campo = re.search(r"^[ \t]*(?:-[ \t]*)?CADUCA:[ \t]*(\S*)", texto, re.M)
        if not campo:
            return
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?!\d)", campo.group(1))
        try:
            fecha = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
        except ValueError:
            fecha = None
        if fecha is None:
            if not retirada:
                ilegibles.append(titulo[:42] + " (CADUCA: " + campo.group(1)[:12] + ")")
            return
        if fecha >= hoy:
            return
        if not retirada:
            vencidas.append(titulo[:42] + " (caduco " + fecha.isoformat() + ")")
    for linea in reg.read_text("utf-8", errors="replace").splitlines():
        if linea.startswith("## "):
            cerrar(titulo, bloque)
            titulo, bloque = linea[3:].strip(), []
        bloque.append(linea)
    cerrar(titulo, bloque)
    if vencidas or ilegibles:
        cuentas = ([str(len(vencidas)) + " entrada(s) vencidas sin retirar"] if vencidas else []) + (
            [str(len(ilegibles)) + " con una CADUCA ilegible (no puede vencer nunca)"] if ilegibles else [])
        return False, (", ".join(cuentas) + ": " + "; ".join(vencidas + ilegibles))[:200]
    return True, "ninguna entrada de REGISTRO.md esta vencida sin aplicar su regla"


def revista_de_runtimes() -> tuple:
    """Quien corre que version de `capa_normativa`, y si alguien lo ha declarado.

    Delega en `proyectos/.claude/hooks/revista_runtimes.py --autoprueba`, que hace DOS cosas: el
    check y la prueba de que el check sabe fallar (le inyecta una deriva y exige enterarse). Un
    comprobador que nunca se ha visto fallar no esta verificado, esta sin estrenar.

    ⚠️ La aceptacion original pedia `check && ! check --inyecta-deriva`. Ese `!` lo expande
    cmd.exe y rompe el comando antes de medir nada, asi que las dos mitades viven ahora dentro de
    `--autoprueba`: un comprobador no puede depender de la sintaxis del shell.

    Nace ROJO y no por capricho: hoy hay cuatro interpretes divergentes y medidos —el venv de
    mcp_smart_context resuelve 0.7.0 con el fuente en 0.16.2, el de eu no tiene el paquete— y
    ninguno esta declarado. Solo pasa arreglando la divergencia o DECLARANDOLA con su motivo, que
    es lo unico que distingue «esto esta pensado» de «esto se pudrio».
    """
    import subprocess
    import sys
    proyectos = _carpeta_de_proyectos()
    guion = proyectos / ".claude" / "hooks" / "revista_runtimes.py"
    if not guion.exists():
        # La ruta ENTERA, no el trozo relativo. Cuando esta sonda salio roja desde un worktree,
        # el mensaje decia `.claude/hooks/revista_runtimes.py` y sonaba a que faltaba el guion;
        # lo que fallaba era la carpeta desde la que se miraba, y eso no se veia.
        return False, "no existe " + str(guion) + ": nadie mide quien corre que"
    try:
        r = subprocess.run([sys.executable, str(guion), "--autoprueba"],
                           capture_output=True, timeout=600, cwd=str(proyectos),
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        # Colgarse no es un veredicto: es no haber podido medir. Estaba como ROJO hasta el
        # 2026-09-01 — el contrato viejo de dos casillas, que obligaba a mentir.
        return None, "la revista se cuelga (>10 min): no es un veredicto, es no haber medido"
    except OSError as e:
        # Bajo carga esta maquina falla al LANZAR procesos. Antes subia como excepcion y el
        # tablero lo pintaba de rojo: una falsa alarma con la forma de las que perseguimos.
        return None, "no se pudo lanzar la revista (" + type(e).__name__ + ")"
    salida = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
    ultima = (salida[-1] if salida else "")[:170]
    if r.returncode == 3:
        return None, ultima.replace("MUDO: ", "") or "la revista no pudo medir"
    if r.returncode != 0:
        return False, ultima or "la revista falla sin mensaje"
    return True, "los interpretes cuadran con el manifiesto, y la revista sabe detectar una deriva"




def _delega(guion: str, verde: str, timeout: int = 900, corte: int = 240,
            usa_salida: bool = True) -> tuple:
    """Corre un comprobador que vive en `scripts/aceptaciones/` y traduce su salida a un color.

    Nace el 2026-08-30 de juntar SIETE copias de este mismo bloque, identicas salvo el nombre del
    guion, el timeout y donde cortaban el mensaje. Cien lineas repetidas, y cada una habria
    necesitado por separado el mismo cambio para entender la tercera casilla — que es la senal de
    que no debian ser siete.

    Traduce asi, y las dos primeras filas son nuevas:

      · el proceso NO LLEGA A ARRANCAR   -> MUDO. Bajo carga esta maquina falla al lanzar procesos
        (OSError 6). Antes eso subia como excepcion y el tablero lo pintaba de ROJO: una falsa
        alarma con la forma exacta de las que llevamos todo el dia persiguiendo.
      · SE CUELGA (timeout)              -> MUDO. Colgarse no es un veredicto: es no haber podido
        medir. Si se cuelga siempre, insistira y la ronda lo sube a ROJO a los dos dias con ronda.
      · sale 3                            -> MUDO. El guion mismo dice que no pudo.
      · sale != 0                         -> ROJO.
      · sale 0                            -> VERDE.
      · el guion NO EXISTE                -> ROJO, y este SI: no es que no se haya podido mirar,
        es que falta el que tenia que mirar. Un mudo lo perdonaria dos dias.
    """
    import subprocess
    import sys
    ruta = RAIZ / "scripts" / "aceptaciones" / guion
    if not ruta.is_file():
        return False, "no existe " + ruta.name
    try:
        r = subprocess.run([sys.executable, str(ruta)], capture_output=True, timeout=timeout,
                           cwd=str(RAIZ), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "se cuelga (>" + str(timeout // 60) + " min): no es un veredicto, es no medir"
    except OSError as e:
        return None, "no se pudo lanzar (" + type(e).__name__ + ": " + str(e)[:80] + ")"
    salida = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
    # Se quitan los TRES prefijos y no solo el del verde: el tablero ya pinta el color con su
    # emoji, y dejarlo daba lineas como «🔴 nombre ROJO: ...», que dicen el color dos veces.
    ultima = (salida[-1] if salida else "")[:corte]
    for prefijo in ("VERDE: ", "ROJO: ", "MUDO: "):
        ultima = ultima.replace(prefijo, "", 1)
    if r.returncode == 3:
        return None, ultima or "no se pudo medir"
    if r.returncode != 0:
        return False, ultima or "falla sin mensaje"
    return True, ((ultima or verde) if usa_salida else verde)


def tableros_corren_solos() -> tuple:
    """Los siete tableros y `--verifica` se ejecutan SOLOS, no cuando alguien se acuerda.

    Nace ROJA el 2026-08-23. Corren automaticamente el pre-commit, los tres Ralph de madrugada y el
    healthcheck; los tableros completos y `--verifica` no los ejecuta nadie.

    Existe porque al encolar ese trabajo dije «me aseguro de que --verifica entre tambien»: una
    promesa en prosa, sin nada que la hiciera cumplirse, tres mensajes despues de explicar por que
    eso no vale. Esto es esa frase convertida en un exit code.
    """
    return _delega("tableros_corren_solos.py", "los tableros y --verifica corren solos, con ejecucion buena y reciente",
                   timeout=600, corte=180, usa_salida=False)


def escaparate_con_guarda() -> tuple:
    """Todo repo PUBLICO tiene la guarda del `pre-push`, y esa guarda ARRANCA.

    La regla es de G (2026-08-24): «github es donde los reclutadores iran a mirar». Vivia escrita
    en prosa en CINCO `CLAUDE.md` —«⚠️ El repo es publico»— y no habia impedido absolutamente nada:
    ni un hook, ni un comprobador, ni un test. Un mecanismo que solo funciona si alguien lo lee no
    es un mecanismo.

    Ahora hay guarda. Pero una guarda es un fichero, y un fichero se borra, se renombra o nunca se
    instalo en el repo que creaste ayer — y un repo publico sin guarda empuja libre, sin señal. Esto
    comprueba que sigue puesta EJECUTANDOLA: un `pre-push` que existe y revienta al arrancar protege
    igual que ninguno, y desde fuera se ven identicos.

    La lista de repos publicos se le pregunta a GitHub, no se mantiene a mano: una lista escrita
    caduca el dia que haces publico uno privado, que es justo cuando mas falta hace.
    """
    return _delega("escaparate_con_guarda.py", "todos los repos publicos tienen la guarda del escaparate y arranca en todos",
                   timeout=600, corte=200, usa_salida=False)


def guardianes_vivos() -> tuple:
    """Los guardianes programados no solo existen: estan activos y su ultimo intento no fallo.

    El censo pregunta si cada guardian esta DESCRITO. Este pregunta si FUNCIONA, y la diferencia
    costo 73 dias sin que nadie la viera: `ClaudeWarmup` —la tarea que llama a `claude -p` a diario
    y con ello renueva el token de refresco— llevaba DESACTIVADA desde el 12 de junio, con 51
    corridas perdidas, y figuraba en el censo tan tranquila. Lo tapaba Ralph, que hace esa misma
    llamada cada noche; pero la cola segura de este repo esta hoy a cero, asi que la tapadera es
    mas fina de lo que parece.

    Es `AUTONOMIA_MUERTA_41_DIAS` otra vez, y mas largo. Un inventario que dice «existe» y no dice
    «funciona» es un inventario que tranquiliza.
    """
    return _delega("guardianes_vivos.py", "todos los guardianes programados propios estan activos y su ultimo intento no fallo",
                   timeout=600, corte=200, usa_salida=False)


def _hook_efectivo():
    """Cual es el pre-commit que git ejecutaria de verdad, o por que no hay ninguno.

    Sale de `guardia_de_commit` para poder APUNTARLO A OTRO SITIO desde un test. Sin esta costura,
    la unica forma de probar la tercera condicion —la unica que prueba algo, que el hook GRITE ante
    una carga envenenada— seria romper el hook real de la maquina. Un guardian que solo se puede
    probar rompiendo el sistema no se prueba nunca, y ese es el estado en que estuvo: sus cinco
    tests existian desde el 2026-08-23 en una rama sin fusionar, pidiendo justamente esto.

    Devuelve `(ruta, "")` si hay hook efectivo y versionado, o `(None, motivo)` con el porque.
    """
    import subprocess

    def git(*a, cwd=RAIZ):
        return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True,
                              timeout=120)

    ruta = git("config", "--get", "core.hooksPath").stdout.strip()
    if not ruta:
        return None, ("core.hooksPath sin definir: el pre-commit solo vive en .git/hooks, que no "
                      "viaja en un clon ni se revisa en un diff")
    hook = _en_el_arbol_propio(ruta) / "pre-commit"
    if not hook.exists():
        # Las DOS rutas: la que dice la config y donde se ha buscado de verdad. Cuando no
        # coinciden —desde un worktree nunca coinciden— la que importa es la segunda, y sin
        # imprimirla este rojo se lee como «falta el hook» en vez de «mira otro sitio».
        return None, ("core.hooksPath apunta a " + ruta + " y en el arbol propio ("
                      + str(hook.parent) + ") no hay pre-commit")
    if git("ls-files", "--error-unmatch", "--", str(hook.relative_to(RAIZ)).replace(chr(92), "/")).returncode != 0:
        return None, ("existe " + ruta + "/pre-commit pero NO esta versionado: sin red de revert "
                      "y sin revisarse en ningun diff")
    return hook, ""


def guardia_de_commit() -> tuple[bool, str]:
    """El pre-commit de este repo tiene que estar VERSIONADO y tiene que GRITAR de verdad.

    Tres condiciones, y las tres hacen falta:

      1. `core.hooksPath` apunta a una carpeta del repo. Un hook que solo vive en `.git/hooks`
         no viaja en un clon, no se revisa en un diff y puede desaparecer sin que nadie se entere.
      2. Ahi hay un `pre-commit` y esta SEGUIDO por git (`git ls-files --error-unmatch`).
         Que exista el fichero no basta: sin versionar no hay red de revert.
      3. Ese hook, corrido contra un repo de pega con un caso ROJO conocido, sale con exit != 0.

    ⚠️ La tercera es la unica que prueba algo. Las dos primeras las aprueba un `touch`, y ese es
    justo el fallo que se persigue: el 2026-08-20 el escaner recorria CERO ficheros y contestaba
    «limpio» por un GIT_DIR heredado. Existir no es funcionar.

    Y se pregunta a git por la ruta EFECTIVA (`rev-parse --git-path hooks`) en vez de mirar
    `.git/hooks` a ciegas: asi se colo el shim fantasma de eu, un pre-commit que git ignoraba y
    que aun asi mentia a quien lo leyera.

    ⚠️ Lo que dice `core.hooksPath` se REANCLA al arbol propio (`_en_el_arbol_propio`), y no es
    cosmetico: esa config es comun a todos los worktrees y hoy vale la ruta absoluta al checkout
    principal, asi que desde cualquier worktree esta sonda juzgaba el `pre-commit` DEL VECINO —y
    reventaba con `ValueError` al pedir su ruta relativa—. Las tres condiciones se comprueban
    sobre el arbol que se esta juzgando, que es el unico que quien corre aqui puede arreglar.
    """
    import subprocess
    import sys

    hook, motivo = _hook_efectivo()
    if hook is None:
        return False, motivo
    try:
        sys.path.insert(0, str(RAIZ / "src"))
        from capa_normativa.vigilante.canario import repo_de_pega
    except Exception as e:
        return False, "no se puede montar el repo de pega (" + type(e).__name__ + ")"
    with repo_de_pega() as pega:
        subprocess.run(["git", "-C", str(pega), "config", "core.hooksPath",
                        str(hook.parent)], capture_output=True, timeout=60)
        r = subprocess.run(["git", "-C", str(pega), "-c", "user.email=canario@local",
                            "-c", "user.name=canario", "commit", "-m", "carga envenenada"],
                           capture_output=True, timeout=600)
    if r.returncode == 0:
        return False, ("el hook DEJO PASAR un commit con un caso rojo conocido: existe pero no "
                       "protege, que es peor que no tenerlo porque parece que si")
    return True, "el pre-commit esta versionado y grita ante una carga envenenada conocida"


def canario_de_los_hooks() -> tuple[bool, str]:
    """Los diez hooks registrados tienen que sobrevivir a basura Y rechazar su carga envenenada.

    Delega en `scripts/canario_hooks.py`, que lee los hooks de `~/.claude/settings.json` en vez de
    listarlos a mano — una lista escrita envejece en silencio, y el dia que se registre uno nuevo
    el canario seguiria diciendo que estan todos cubiertos.

    Dos mitades, y solo la primera se puede comprobar hoy:
      · ROBUSTEZ: ante una carga malformada, terminan sin reventar y sin bloquear. Los diez pasan.
      · ENVENENADA: la entrada que cada uno DEBE rechazar. Eso depende de que vigila cada hook y
        no se puede escribir en general, asi que se declara caso por caso — y el canario SALTA
        ante un hook sin caso, en vez de pasar de largo, copiando a `canario(DETECTORES)`.

    Nace ROJO con 9 hooks sin caso declarado. Se pone verde declarandolos, que es el trabajo: no
    se aprueba escribiendo nada en el comprobador.
    """
    import subprocess
    import sys
    guion = RAIZ / "scripts" / "canario_hooks.py"
    if not guion.exists():
        return False, "no existe scripts/canario_hooks.py: nadie comprueba los hooks"
    try:
        r = subprocess.run([sys.executable, str(guion)], capture_output=True, timeout=900,
                           cwd=str(RAIZ), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "el canario de los hooks se cuelga (>15 min): eso no es un veredicto"
    except OSError as e:
        return None, "no se pudo lanzar el canario (" + type(e).__name__ + ")"
    salida = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
    ultima = (salida[-1] if salida else "")
    if r.returncode == 3:
        return None, ultima.replace("MUDO: ", "")[:180] or "no se pudo medir"
    if r.returncode != 0:
        util = [l for l in salida if l.strip().startswith(chr(183))]
        return False, (util[0].strip() if util else (ultima or "falla sin mensaje"))[:180]
    # El recuento sale del propio canario y NO se escribe aqui. Hasta el 2026-08-30 esta linea
    # decia «los 10 hooks» con el numero a mano: el dia que se registrara el once, el tablero
    # habria seguido diciendo diez. Una cifra escrita a mano en un mensaje de VERDE es una
    # mentira con fecha de caducidad, y encima en el sitio que nadie relee.
    return True, (ultima.replace("VERDE: ", "")[:180]
                  or "los hooks sobreviven a basura y rechazan su carga envenenada")


CUMPLIDAS = {
    "inv-para-que-el-healthcheck-si-el-tablero": (
        "cumplida el 2026-08-26, retirada del tablero ese mismo dia. Pedia DECIDIR para que "
        "sirve `healthcheck.py` si el tablero se verifica a si mismo con mutacion y el no. La "
        "decision esta en docs/decisiones/HEALTHCHECK_VS_TABLEROS.md y da veredicto para los "
        "NUEVE checks: siete vigilan cosas que se rompen solas (HTTP, SQLite, LanceDB, Sync, "
        "ultimo reindex, procesos, fuga AppX) y por eso el healthcheck se queda; `Proyectos` "
        "deberia irse al tablero y `Docs freshness` se queda a proposito por estar enchufado "
        "al encolado automatico. Y al reves: `guardianes-vivos` vive en el tablero vigilando el "
        "mundo, que es por lo que el reindexado muerto a las 14:00 no se vio hasta las 19:30."
    ),
    "canario-completo": (
        "cumplida el 2026-08-23, retirada del tablero ese mismo dia. Pedia que los CUATRO "
        "detectores del vigilante tuvieran caso rojo en CASOS, para que `canario(DETECTORES)` "
        "dejara de lanzar por falta de cobertura. Los cuatro lo tienen y el canario los ve "
        "saltar. Su relevo natural es `canario-de-los-hooks`: el mismo contrato aplicado a los "
        "diez hooks de settings.json, que hoy nace ROJO con nueve sin caso declarado."),
    "contexto-propio": (
        "cumplida el 2026-08-23, retirada del tablero ese mismo dia. Pedia que capa-normativa "
        "tuviera cadena de checkpoints PROPIA en vez de archivar sus sesiones bajo mcp y "
        "ponerse_wenorro, que fue lo que corrompio la medicion del 2026-08-20. Existen las tres "
        "piezas: Contexto/capa-normativa, docs/CN_REFERENCIA_CORE.md y su entrada en "
        "projects_config.yaml. Mientras siguio en el tablero salia VERDE y dejaba --verifica en "
        "ROJO PERMANENTE para todo lo demas, que es como se deja de correr una verificacion."),
}

SIN_MUTACION = {
    "nada-vive-solo-fuera-de-main":
        "nace VERDE, no rojo: su artefacto es una AUSENCIA -que nada viva fuera de "
        "main- y una ausencia no se fabrica creando un fichero. Su cambio de color lo "
        "cubre tests/test_nada_vive_solo_fuera_de_main.py, que le falsifica la pieza "
        "compartida a la que pregunta: VERDE cuando contesta que no hay nada escondido, "
        "ROJO cuando encuentra algo -y comprobando que dice QUE-, y las TRES formas de no "
        "haber podido mirar, que nunca son un aprobado: la pieza ausente -nombrandola-, la "
        "pieza que no se puede ejecutar, y su exit 2, que se declara NO SE PUDO MEDIR y no "
        "rojo a secas. Tambien fija la PREGUNTA: que le pasa ESTE repo y los ACEPTADOS, "
        "porque una pieza generica a la que no se le dice donde mirar contesta que todo bien",
    "sabotaje-del-cableado":
        "no se muta creando un fichero: su veredicto sale de MUTAR EL PROPIO TABLERO y correr la "
        "suite entera, asi que un artefacto en disco no cambia lo que conteste. Y mutarlo con la "
        "maquina vieja seria circular. Su cambio de color lo cubre "
        "tests/test_sabotaje_del_cableado.py, que le falsifica el oraculo: ROJO cuando la suite "
        "no protesta ante una pieza saboteada (nombrandola), VERDE cuando protesta por cada una, "
        "MUDO si la suite YA FALLA antes de mutar —un juez que ya grita no puede juzgar—, MUDO "
        "con cambios sin guardar, ROJO con cero piezas, y sobre todo que el tablero VUELVE "
        "INTACTO aunque la suite reviente a mitad, comprobado por huella.",
    "ci-de-los-publicos-en-verde":
        "no se muta creando un fichero: pregunta a GitHub por la ULTIMA corrida de CI de cada repo "
        "publico, y un artefacto en disco no cambia lo que GitHub conteste. Su cambio de color lo cubre "
        "tests/test_ci_de_los_publicos.py, que le falsifica la respuesta de `gh`: VERDE con la ultima en "
        "verde, ROJO cuando fallo (y comprobando que dice EN QUE repo y CUANDO), VERDE-informando cuando "
        "un repo no tiene CI —que no es lo mismo que tenerla rota—, VERDE con una corrida EN CURSO, y "
        "y MUDO cuando gh no contesta o no llega a lanzarse. Es el PRIMERO que estrena la tercera "
        "casilla, y por un motivo que no tiene otra salida: desde dentro no hay forma de saber si "
        "el impedimento es un tropiezo de red o que gh no este instalado. Diciendo MUDO no hace "
        "falta saberlo — si es permanente insistira, y la ronda lo sube a ROJO sola a los dos dias "
        "CON ronda. El test tambien fija la linea entre las dos casillas: cero repos publicos SI "
        "es ROJO, porque ahi gh ha contestado, y ha contestado algo imposible.",
    "ci-sin-frenazo":
        "no se muta creando un fichero: pregunta a GitHub por la duracion de las corridas en verde de cada "
        "repo publico, y un artefacto en disco no cambia lo que GitHub conteste. Su cambio de color lo cubre "
        "tests/test_ci_sin_frenazo.py, que le falsifica la respuesta de `gh`: ROJO con un frenazo de verdad "
        "(el caso real, 181 s frente a 90 de mediana, nombrando repo y workflow), VERDE con el ruido de un job "
        "corto, con la cola de espera, con una corrida roja y sin historia con que comparar, y MUDO cuando gh "
        "no contesta.",
    "exenciones-no-suben":
        "no se muta creando un fichero: su veredicto sale de leer SIN_MUTACION EN MEMORIA, asi que "
        "un artefacto en disco no le cambia de color. Y si — se cuenta a si mismo entre los exentos, que "
        "es exactamente la deuda que existe para bajar; disimularlo seria el primer sitio donde este trinquete "
        "empezaria a mentir. Su cambio de color lo cubre tests/test_exenciones_no_suben.py, que le monta lineas "
        "base de pega en un temporal: VERDE cuando nada sube, ROJO con una exencion NUEVA, ROJO cuando una "
        "coartada apunta a OTRO test, ROJO con el tope flojo, y ROJO cuando no se puede leer el tablero — que "
        "es la trampa de aprobar en vacio.",
    "piezas-compartidas-al-dia":
        "no se muta creando un fichero: compara los CINCO repos reales entre si, asi que una mutacion "
        "tendria que ensuciar un repo de verdad. Su cambio de color lo cubre tests/test_piezas_compartidas_al_dia.py, "
        "que monta repos de pega en un temporal: VERDE con tres copias identicas, ROJO cuando una se queda "
        "atras (y comprobando que nombra QUE falta y DONDE), ROJO cuando una copia DIVERGE —el caso que "
        "un detector de ausencias NO ve, y es peor porque desde fuera parece propagada—, VERDE cuando algo "
        "existe en UNA sola copia —que es codigo propio, no un desfase—, VERDE cuando dos ficheros solo "
        "comparten NOMBRE, VERDE-PERO-INFORMANDO cuando falta una pieza de MAQUINARIA que ese repo no usa "
        "—`_fabrica_bug` falta en mcp, pero mcp no tiene tabla `_BUGS`: copiarla seria codigo muerto, y un "
        "rojo que exige una decision de diseño para cerrarse se aprende a ignorar—, y ROJO cuando no se "
        "puede mirar, que es la trampa de aprobar en vacio. "
        "Desde el 2026-08-30 mira tambien los AJUSTES de modulo —topes, suelos, umbrales—, que hasta "
        "entonces quedaban fuera del extractor: ROJO cuando un `_TOPE` compartido vale 28 en un repo y 40 "
        "en otro (incluidos los negativos, que en el AST no son constantes sino un menos aplicado a un "
        "numero), VERDE-PERO-INFORMANDO cuando un ajuste falta en un repo —que no tenga el tope significa "
        "que no tiene la maquinaria que lo usa, y copiarle el numero seria una constante muerta—, VERDE "
        "cuando tres formas de escribir el mismo 28 (`28`, `0o34`, `0x1C`) coinciden, y VERDE cuando un "
        "REGISTRO diverge a proposito. Ese ultimo es el caso feo que decidio el criterio: se separa ajuste "
        "de contenido por la FORMA DEL VALOR y no por la convencion del nombre, porque medido ese dia sobre "
        "los cinco repos hay 17 asignaciones de modulo compartidas y las 5 que divergen son `dict` que DEBEN "
        "diferir (`COMPROBADORES`, `SIN_MUTACION`, `ARTEFACTOS`, `CUMPLIDAS`, `_INV`) — el criterio por "
        "nombre habria creado 4 rojos nuevos y los 4 falsos, y ademas se le habria escapado "
        "`_TOPE_SIN_COMPROBADOR` por empezar con guion bajo. Las cinco ramas nuevas se verificaron POR "
        "MUTACION el 2026-08-30: cuatro roturas del fuente (devolver el extractor a solo funciones, colar "
        "`ast.Dict` como ajuste, quitar la rama `UnaryOp`, quitar la guarda del prefijo `test_`), cada una "
        "pone rojos exactamente los tests que le tocan, y el sha256 del guion vuelve intacto.",
    "escaparate-sin-rutas-de-casa":
        "no se muta escribiendo un fichero: interroga a los repos PUBLICOS de verdad con `git ls-files`, "
        "asi que una mutacion tendria que ensuciar un repo real. Su cambio de color se verifico en las DOS "
        "direcciones el 2026-08-24 con tests/test_escaparate_sin_rutas_de_casa.py, que monta repos de "
        "mentira en un temporal: ROJO con una ruta de casa dentro, VERDE sin ella, y ROJO tambien cuando "
        "no se puede preguntar (cero repos publicos, o `gh` mudo) — que es la trampa de aprobar en vacio.",
    "escaparate-con-guarda":
        "no se muta creando un fichero: pregunta a GitHub que repos son publicos y EJECUTA la "
        "guarda de cada uno, y eso no se fabrica con un artefacto. Su rojo SI esta cubierto por "
        "tests que lo ejercitan — tests/test_escaparate.py comprueba que un repo publico sin "
        "guarda sale ROJO, que si `gh` no contesta es ROJO en vez de «todos la tienen», que cero "
        "repos publicos es sospechoso y no limpio, y que sin el guion compartido tambien es ROJO. "
        "Verificado ademas a mano el 2026-08-24 quitandole la guarda a ryse-publico: rojo, y "
        "verde al devolverla.",
    "guardianes-vivos":
        "no se muta creando un fichero: pregunta al Programador de tareas de Windows por el "
        "estado y el ultimo resultado de cada tarea, y eso no se fabrica con un fichero. Su rojo "
        "SI esta cubierto por tests que lo ejercitan — tests/test_guardianes_vivos.py comprueba "
        "que una DESACTIVADA sale muerta, que una activa sin correr desde hace meses tambien, "
        "que 267009 (corriendo AHORA) NO es muerte, y que si el Programador no contesta es ROJO "
        "en vez de «ningun guardian muerto».",
    "canario-de-los-hooks": ("no se muta creando un fichero: interroga a los hooks REALES registrados en settings.json, dandoles cargas por stdin y leyendo su exit code. Su rojo de hoy son 9 hooks sin caso envenenado declarado, y solo baja declarandolos."
        " · COARTADA: tests/test_canario_de_los_hooks.py lo apunta a un settings.json de pega "
        "via CLAUDE_SETTINGS y exige ROJO cuando el hook se traga la carga envenenada, VERDE "
        "cuando la rechaza, y trae su propio guarda de que la redireccion funciona."),
    "guardia-de-commit": ("no se muta creando un fichero: su condicion que importa es que el hook GRITE ante una carga envenenada, y eso lo prueba montando un repo de pega e intentando un commit real. Un touch pasa las dos primeras condiciones y falla la tercera, que es el punto."
        " · COARTADA: tests/test_guardia_de_commit.py apunta `_hook_efectivo` a un hook de pega "
        "y exige ROJO cuando se traga la carga envenenada y VERDE cuando grita — mas un test de "
        "que el hook de pega se ejecuta de verdad, para que el verde no sea por no haber corrido."),
    "tableros-corren-solos": ("no se muta creando un fichero: su rojo sale de preguntarle al Programador de tareas de Windows si algo ejecuta `aceptacion.py` y `--verifica`, y si esa ejecucion termino bien y es reciente. Su ROJO lo cubre tests/test_tableros_corren_solos.py, que le inyecta el mundo: sin tarea, con tarea que corre los tableros pero NO --verifica, registrada pero fallando, registrada pero de hace un mes, y cero tareas legibles (ROJO, para que no apruebe en vacio) — mas el control en verde. Desde el 2026-10-04 tambien el censo de la ronda: un censo que ENCOGIO en su historial y un historial que no se pudo leer (los dos ROJO); y tests/test_ronda_de_tableros.py le da a `censo_en_regla` cada rojo del denominador por separado (tablero fuera sin baja, nuevo sin censar, baja sin fecha, motivo corto, baja de uno que sigue)."),
    "revista-de-runtimes": ("no se muta creando un fichero: su rojo sale de INTERROGAR a cada interprete del sistema por la version que resuelve. Y su propia `--autoprueba` ya hace la verificacion por mutacion, en CUATRO frentes (2026-08-25):"
        " inyecta una deriva de version DECLARADA en el manifiesto y exige la frase de esa rama;"
        " inyecta un interprete marcado como alias y exige la frase de la rama de alias;"
        " y ejercita `_es_alias_appx` en las dos direcciones — un fichero de 0 bytes fabricado tiene"
        " que dar True y `sys.executable` tiene que dar False."
        " · COARTADA: las cuatro se verificaron rompiendo el fuente a proposito y viendo la autoprueba"
        " ponerse ROJA en las cuatro. Las aserciones piden la FRASE de cada rama y no el nombre del"
        " cebo: pedir el nombre daba verde por el motivo equivocado —un cebo tampoco esta declarado,"
        " asi que el bucle lo denunciaba como intruso— y con eso una rama entera podia estar muerta."),
    "registro-sin-caducados": ("no se muta creando un fichero: su rojo depende de la FECHA de hoy contra las de REGISTRO.md, no de que exista nada. Se pone rojo el solo cuando algo caduca, y solo pasa retirando lo caducado o renovando su fecha con señal de uso real."
        " · COARTADA: tests/test_registro_sin_caducados.py apunta `REGISTRO` a ficheros de pega "
        "y exige ROJO con una entrada vencida sin retirar, VERDE con la MISMA ya retirada, y ROJO "
        "cuando el fichero no existe — que es la mitad que impide aprobar en vacio."),
    "sondas-miran-su-arbol": ("no se muta creando un fichero: su rojo no depende de que exista "
                              "nada, sino de lo que TOCAN las demas sondas al ejecutarse. Se "
                              "verifica al reves — apuntando una sonda a un arbol hermano y "
                              "exigiendo que salte —, y eso lo cubre tests/test_arbol_propio.py, "
                              "donde cada puerta vigilada tiene su propio caso rojo."
        " · COARTADA: tests/test_sondas_miran_su_arbol.py monta un repo con worktree anidado y "
        "mete una sonda que lee el arbol de al lado, exigiendo ROJO; y otra que solo mira lo suyo, "
        "exigiendo VERDE. Antes citaba tests/test_arbol_propio.py, que prueba el MODULO y nunca "
        "ejecuta este comprobador — o sea que el que vigila a los demas era el unico sin coartada."),
    'bug-git-como-subcadena-apaga': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-versionados-descarta-en-silencio': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-emit-check-grita-deriva': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-el-pip-install-del': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-el-barrido-dice-4': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-init-reparte-un-expires': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-el-usage-del-vigilante': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-una-rama-sin-la': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-un-operador-de-comparacion': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-branch-note-se-parsea': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-emit-pierde-el-provenance': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'bug-check-sale-con-1': 'no se muta creando un fichero: exige que un TEST NOMBRADO exista y PASE. Un stub vacio sale 4 (sin escribir), no 0 — y el comprobador distingue esos dos rojos. Su ROJO es su estado natural hoy: el defecto lo verifico un esceptico EJECUTANDO el codigo.',
    'inv-revista-de-runtimes-quien-corre': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-test-hechos-que-caducan-barre': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-capa-normativa-es-el-unico': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-audit-settings-source-sh-no': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-autohealth-monitor-py-con-guion': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-registro-md-session-start-sh': 'no se muta creando un fichero: enumera el estado real de la maquina (Programador de tareas, settings, repos). Su rojo SI esta cubierto por tests que lo ejercitan — tests/test_censo_de_guardianes.py comprueba que una fuente que no contesta sale ROJO en vez de contar menos guardianes, que 0 enumerados es ROJO aunque el censo este impecable, y que un guardian nuevo lo pone rojo solo.',
    'inv-canario-py-aceptacion-py-verifica': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-capa-normativa-declarado-en-el': 'no se muta creando un fichero: su aceptacion interroga el estado real del sistema (tareas programadas, logs, config, indices). Nacio ROJO —comprobado ejecutandolo— y lo escribio un esceptico independiente, no quien hara el trabajo.',
    'inv-capa-normativa-sin-pre-commit': 'no se muta creando un fichero: su aceptacion es un comando que interroga el estado real del sistema. Nacio ROJO y se comprobo EJECUTANDOLO desde este arbol el 2026-08-23, al re-ubicarla desde pw-ralph — alli su arreglo caia fuera del worktree y no habia forma de cerrarla.',
}
#: Comprobadores que `--verifica` muta FABRICANDO su artefacto: rojo -> se crea -> verde -> se
#: borra -> rojo otra vez. Es mas fuerte que una exencion de `SIN_MUTACION`, porque no se cree la
#: palabra de nadie: ve al comprobador cambiar de color en las dos direcciones.
ARTEFACTOS = {
    # El stub nombra los nueve checks porque eso es justo lo que la aceptacion exige. Si algun dia
    # se anade un check a healthcheck.py, la aceptacion NO se entera a proposito (lleva los nueve
    # congelados dentro): la promesa es sobre la decision, no sobre mantener un registro al dia.
}
def escaparate_sin_rutas_de_casa() -> tuple:
    """Ningun repo PUBLICO versiona la ruta de casa de G.

    La guarda `pre-push` vigila LA PUERTA: lo que va a salir en el proximo empujon. Eso deja fuera
    todo lo que ya esta dentro — lo publicado antes de que la guarda existiera, o lo que entro con
    un `--no-verify`. Un portero no es un inventario, y hacen falta los dos.

    MEDIDO el 2026-08-24, con la guarda verde e instalada en los seis repos publicos: 24 ficheros
    ya publicados llevaban `…/Users/<usuario>` dentro. Las dos cosas eran ciertas a la vez.

    Separa lo ya empujado de lo que no, porque el arreglo tiene precios distintos: antes de empujar
    es una reescritura local sin victimas; despues exige force-push sobre historia publica, y eso
    lo decide G. Delega en scripts/aceptaciones/escaparate_sin_rutas_de_casa.py.
    """
    return _delega("escaparate_sin_rutas_de_casa.py", "sin rutas de casa",
                   timeout=900, corte=260)


def piezas_compartidas_al_dia() -> tuple:
    """Una pieza que vive en varios repos no puede quedarse atras en uno solo.

    Cinco repos independientes comparten COPIAS del mismo arnes. Nada sabe que son la misma cosa:
    git no las relaciona y ningun tablero las compara, asi que el unico vinculo es que alguien se
    acuerde de que existen en plural.

    MEDIDO el 2026-08-25: una comprobacion arreglada ese dia en capa-normativa y mcp_smart_context
    NO llego a los otros tres. La anterior de la misma familia si estaba en todos — o sea que la
    propagacion funciona cuando alguien se acuerda, y falla en silencio cuando no.

    Y falla hacia el lado peligroso: el repo que se queda atras NO se pone rojo. Simplemente no
    tiene el detector, asi que no detecta, y su tablero sigue verde diciendo que todo esta bien.

    La lista de piezas se DERIVA de los ficheros (misma ruta en 2+ repos, con contenido parecido),
    no se escribe: una lista a mano envejeceria igual que el problema que intenta resolver.
    Delega en scripts/aceptaciones/piezas_compartidas_al_dia.py.
    """
    return _delega("piezas_compartidas_al_dia.py", "todas al dia",
                   timeout=900, corte=260)


def exenciones_no_suben() -> tuple:
    """La lista de exentos del pase de mutacion solo puede DECRECER.

    MEDIDO el 2026-08-30: `--verifica` imprimia «0/0 verificados por mutacion (31 declarados no
    mutables)» y pasaba. El pase adversarial que existe para atacar a los comprobadores no atacaba
    a ninguno, y un 0 de 0 es un 100 %. La unica guarda sobre ese numero era que no fuera negativo.

    No se vacio por dejadez: los comprobadores se hicieron MEJORES que el simulacro. La mutacion
    sabe un solo truco —crear un fichero— y ellos fueron pasando a interrogar el mundo real, contra
    lo que ese truco no hace nada. Treinta de las treinta y una exenciones empiezan literalmente
    por «no se muta creando un fichero».

    Se usa el trinquete del PROPIO paquete (`capa_normativa.vigilante.trinquete`) en vez de escribir
    una comprobacion nueva: su interfaz toma un diccionario nombre->valor, que es exactamente lo que
    es SIN_MUTACION. Delega en scripts/aceptaciones/exenciones_no_suben.py.
    """
    return _delega("exenciones_no_suben.py", "el tope aguanta",
                   timeout=600, corte=240)


def ci_de_los_publicos_en_verde() -> tuple:
    """La ultima corrida de CI de cada repo publico tiene que estar en verde.

    MEDIDO el 2026-08-30: la CI de capa-normativa estuvo ROJA desde el 24 hasta el 30 — seis dias,
    diez corridas fallidas seguidas, y nadie se entero. Se descubrio por casualidad.

    Lo que fallaba no era grave. Lo grave era el silencio: los tableros SI se leen (ronda diaria,
    aviso al arrancar sesion) y la CI no tenia ni una cosa ni la otra. Este comprobador es el
    puente que mete su resultado en el sitio que si se mira.

    Delega en scripts/aceptaciones/ci_de_los_publicos_en_verde.py.
    """
    return _delega("ci_de_los_publicos_en_verde.py", "todas en verde",
                   timeout=900, corte=240)


def ci_sin_frenazo() -> tuple:
    """La ultima CI en verde de cada repo publico no tarda mucho mas que las suyas de siempre.

    Nace el 2026-10-23, la tercera capa de la propuesta de tests que le llego a G (G-32, las skills
    test-audit y test-performance, el hook test_por_caso): una suite que engorda no falla, va
    tardando un poco mas cada vez y nadie lo ve. Nace ROJA: la CI de este mismo repo tardo 181 s
    frente a 90 s de mediana.

    Delega en scripts/aceptaciones/ci_sin_frenazo.py.
    """
    return _delega("ci_sin_frenazo.py", "la CI va a su ritmo de siempre", timeout=900, corte=240)


def sabotaje_del_cableado() -> tuple:
    """Ninguna pieza del tablero puede quedarse INCAPAZ DE PONERSE ROJA sin que nadie lo note.

    Le voltea los `return False` a cada pieza de cableado —dejandola fisicamente incapaz de dar
    un veredicto negativo— y corre la suite entera. Si nadie protesta, esa pieza no la vigila
    nada, y todo comprobador que cuelgue de ella es decorativo.

    OCUPA EL SITIO del pase de mutacion viejo, que el 2026-08-30 se descubrio muerto: ARTEFACTOS
    vacio, `0/0 verificados` —que se lee como un 100 %— y sin forma de revivir, porque su unica
    mentira era plantar un fichero en el suelo y aqui nadie mira el suelo.

    NACE ROJO con dos piezas ciegas (`_delega`, del que cuelgan 7 comprobadores, y
    `revista_de_runtimes`). Se cierra escribiendo los tests que faltan, no tocando esto.

    Cuesta ~10 min la primera vez y ~0 despues: recuerda su veredicto mientras ni el tablero ni
    un solo test cambien, que es exactamente lo que puede cambiar la respuesta.
    """
    return _delega("sabotaje_del_cableado.py", "todas las piezas de cableado estan vigiladas",
                   timeout=2400, corte=300)


def nada_vive_solo_fuera_de_main():
    u"""ROJO si algun fichero existe SOLO fuera de `main`: en un commit no fusionado, colgando de
    un stash, o sin commitear en otro worktree de este repo.

    ## Por que existe

    Un agente que trabaja solo acumula sitios donde el trabajo se esconde: ramas de prueba que se
    borran, commits vivos solo por el reflog, `stash` olvidados, worktrees abandonados. Y la
    costumbre sana --limpiar lo que sobra-- es la que destruye lo que estaba escondido.

    Caso real (2026-09-16, en otro repo de la misma maquina): un `stash` de 24 dias cuyo contenido
    propio eran dos lineas de comentario sin valor. Era lo UNICO que mantenia alcanzable el commit
    padre de una rama ya borrada, y ahi vivian los datos de prueba de un defecto abierto. Borrarlo
    los habria destruido sin dejar rastro. **Lo que parecia basura era el ancla.**

    ## No lo implementa: PREGUNTA a la pieza compartida

    `agent-gates/bin/nada_vive_solo_fuera_de_main.py`, generica y solo-contesta. Aqui no se copia:
    varias copias divergen, y una sola implementacion con varios consumidores es el patron que ya
    usa el vigilante del `pre-commit`.

    🔑 Y la ausencia cae del lado que DICE ALGO: si la pieza no esta, esto sale ROJO nombrandola.
    Un comprobador que se pone verde porque su herramienta no aparecio es el peor modo de fallo
    posible -- el hueco se tapa solo y nadie se entera.

    ## Lo que NO pregunta, y es deliberado

    No pregunta *«hay stashes?»*. Un stash no es un problema por existir, y eso saldria rojo cada
    noche para siempre hasta que alguien lo borre: un aviso que no se apaga ensena a ignorar los
    avisos, y encima empuja al gesto que destruye. Pregunta por el CONTENIDO --la linea mas
    distintiva, buscada en la rama-- asi que un rescate renombrado y con cabecera cuenta como a
    salvo.

    En `SIN_MUTACION` porque nace VERDE: su artefacto es una ausencia, y una ausencia no se
    fabrica.
    """
    # Importados AQUI y no arriba: es menos invasivo en un fichero de 1.200 lineas que ya
    # funciona, y hace la funcion autocontenida -- se puede mover de tablero copiandola.
    import subprocess
    import sys

    #: Ficheros cuya perdida se ACEPTA por escrito, con su motivo. Es la unica exencion y queda en
    #: el diff para que alguien pueda discutirla.
    ACEPTADOS = {
        ".prueba_hook.txt": "fichero de una linea para probar un hook; se regenera al probarlo",
    }

    pieza = RAIZ_PROYECTOS / "agent-gates" / "bin" / "nada_vive_solo_fuera_de_main.py"
    if not pieza.exists():
        return False, "falta " + str(pieza) + ": NO se pudo comprobar, y eso no es un aprobado"
    try:
        r = subprocess.run([sys.executable, str(pieza), "--repo", str(RAIZ),
                            "--acepta", *ACEPTADOS],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300,
                           encoding="utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        return False, "no pude ejecutar la pieza (" + type(e).__name__ + "): no se pudo medir"
    primera = (r.stdout.strip().splitlines() or ["sin salida"])[0]
    if r.returncode == 0:
        return True, primera
    return False, primera + (" [exit 2: no se pudo medir]" if r.returncode == 2 else "")


COMPROBADORES = {
    "nada-vive-solo-fuera-de-main": nada_vive_solo_fuera_de_main,
    "sabotaje-del-cableado": sabotaje_del_cableado,
    "ci-de-los-publicos-en-verde": ci_de_los_publicos_en_verde,
    "ci-sin-frenazo": ci_sin_frenazo,
    "exenciones-no-suben": exenciones_no_suben,
    "piezas-compartidas-al-dia": piezas_compartidas_al_dia,
    "escaparate-sin-rutas-de-casa": escaparate_sin_rutas_de_casa,
    "canario-de-los-hooks": canario_de_los_hooks,
    "guardia-de-commit": guardia_de_commit,
    "guardianes-vivos": guardianes_vivos,
    "escaparate-con-guarda": escaparate_con_guarda,
    "tableros-corren-solos": tableros_corren_solos,
    "revista-de-runtimes": revista_de_runtimes,
    "registro-sin-caducados": registro_sin_caducados,
    'inv-revista-de-runtimes-quien-corre': _fabrica_inv('inv-revista-de-runtimes-quien-corre', *_INV['inv-revista-de-runtimes-quien-corre']),
    'inv-test-hechos-que-caducan-barre': _fabrica_inv('inv-test-hechos-que-caducan-barre', *_INV['inv-test-hechos-que-caducan-barre']),
    'inv-capa-normativa-es-el-unico': _fabrica_inv('inv-capa-normativa-es-el-unico', *_INV['inv-capa-normativa-es-el-unico']),
    'inv-audit-settings-source-sh-no': _fabrica_inv('inv-audit-settings-source-sh-no', *_INV['inv-audit-settings-source-sh-no']),
    'inv-autohealth-monitor-py-con-guion': _fabrica_inv('inv-autohealth-monitor-py-con-guion', *_INV['inv-autohealth-monitor-py-con-guion']),
    'inv-registro-md-session-start-sh': _fabrica_inv('inv-registro-md-session-start-sh', *_INV['inv-registro-md-session-start-sh']),
    'inv-canario-py-aceptacion-py-verifica': _fabrica_inv('inv-canario-py-aceptacion-py-verifica', *_INV['inv-canario-py-aceptacion-py-verifica']),
    'inv-capa-normativa-declarado-en-el': _fabrica_inv('inv-capa-normativa-declarado-en-el', *_INV['inv-capa-normativa-declarado-en-el']),
    "bug-git-como-subcadena-apaga": _fabrica_bug("bug-git-como-subcadena-apaga", *_BUGS["bug-git-como-subcadena-apaga"]),
    "bug-versionados-descarta-en-silencio": _fabrica_bug("bug-versionados-descarta-en-silencio", *_BUGS["bug-versionados-descarta-en-silencio"]),
    "bug-emit-check-grita-deriva": _fabrica_bug("bug-emit-check-grita-deriva", *_BUGS["bug-emit-check-grita-deriva"]),
    "bug-el-pip-install-del": _fabrica_bug("bug-el-pip-install-del", *_BUGS["bug-el-pip-install-del"]),
    "bug-el-barrido-dice-4": _fabrica_bug("bug-el-barrido-dice-4", *_BUGS["bug-el-barrido-dice-4"]),
    "bug-init-reparte-un-expires": _fabrica_bug("bug-init-reparte-un-expires", *_BUGS["bug-init-reparte-un-expires"]),
    "bug-el-usage-del-vigilante": _fabrica_bug("bug-el-usage-del-vigilante", *_BUGS["bug-el-usage-del-vigilante"]),
    "bug-una-rama-sin-la": _fabrica_bug("bug-una-rama-sin-la", *_BUGS["bug-una-rama-sin-la"]),
    "bug-un-operador-de-comparacion": _fabrica_bug("bug-un-operador-de-comparacion", *_BUGS["bug-un-operador-de-comparacion"]),
    "bug-branch-note-se-parsea": _fabrica_bug("bug-branch-note-se-parsea", *_BUGS["bug-branch-note-se-parsea"]),
    "bug-emit-pierde-el-provenance": _fabrica_bug("bug-emit-pierde-el-provenance", *_BUGS["bug-emit-pierde-el-provenance"]),
    "bug-check-sale-con-1": _fabrica_bug("bug-check-sale-con-1", *_BUGS["bug-check-sale-con-1"]),
    "sondas-miran-su-arbol": sondas_miran_su_arbol,
    'inv-capa-normativa-sin-pre-commit': _fabrica_inv('inv-capa-normativa-sin-pre-commit', *_INV['inv-capa-normativa-sin-pre-commit']),
}


#: LA COARTADA DE LOS FABRICADOS, escrita UNA vez para el conjunto exacto al que aplica.
#:
#: `tests/test_coartada_de_los_no_mutables.py` exige que toda entrada de `SIN_MUTACION` nombre algo
#: que haya VISTO a ese comprobador cambiar de color — «el comprobador, o LA FABRICA QUE LO
#: PRODUCE». Los comprobadores de `_BUGS` y `_INV` no son funciones sueltas: los fabrica
#: `_fabrica_bug` / `_fabrica_inv`, y esa fabrica si esta ejercida en los tres desenlaces (verde,
#: sin escribir, existe-y-falla) y en los dos del inv (exit 0 / exit != 0).
#:
#: Se anota aqui en vez de copiar la misma frase en veinte entradas, y no es pereza: el 2026-08-24
#: se midio que OCHO exenciones compartian un texto identico copiado a mano, y ese es justo el
#: modo en que estas listas dejan de decir la verdad. Se aplica SOLO a los fabricados, detectados
#: igual que lo hace el test (`<locals>` en el `__qualname__`), para que un comprobador escrito a
#: mano no herede una coartada que no ha ganado.
_COARTADA_DE_FABRICA = (
    " · COARTADA: lo produce una fabrica, y la fabrica esta ejercida en "
    "tests/test_fabricas_del_tablero.py — que la ve pasar por sus tres desenlaces, no solo por el "
    "verde."
)
for _n, _fn in COMPROBADORES.items():
    if _n in SIN_MUTACION and "<locals>" in getattr(_fn, "__qualname__", ""):
        SIN_MUTACION[_n] = str(SIN_MUTACION[_n]) + _COARTADA_DE_FABRICA


# ── MUTACIÓN: un comprobador en el que se puede confiar es uno que se ha VISTO cambiar ──
#
# Un comprobador rojo porque la promesa sigue abierta y uno rojo porque su ruta está mal son
# indistinguibles mirando el tablero — y el segundo se queda rojo para siempre, convirtiendo el
# tablero en ruido. Así que el tablero se ataca a sí mismo: fabrica el artefacto → tiene que
# ponerse VERDE → lo quita → tiene que volver a ROJO.
#
#     python scripts/aceptacion.py --verifica
#
# Nació de un pase adversarial del 2026-08-20 que encontró que el gate aceptaba comprobadores
# VERDES DE NACIMIENTO. Esto es ese pase, mecanizado, para no depender de que a alguien se le
# ocurra pedirlo.


def _verifica(solo: str | None = None) -> int:
    import hashlib
    malos = []
    for nombre, fn in COMPROBADORES.items():
        if solo is not None and nombre != solo:
            continue
        if nombre in SIN_MUTACION:
            print("  " + chr(9898) + " " + nombre.ljust(24) + " sin mutar: " + SIN_MUTACION[nombre])
            continue
        artefactos = ARTEFACTOS.get(nombre)
        if not artefactos:
            malos.append((nombre, "ni ARTEFACTOS ni SIN_MUTACION: nadie ha dicho como se comprueba"))
            continue
        antes = fn()[0]
        creados = []
        try:
            for ruta, contenido in artefactos:
                p = Path(ruta)
                if p.exists():
                    continue  # jamás se toca algo que ya existe
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(contenido, encoding="utf-8")
                # Se hashea lo que QUEDA EN DISCO, no lo que creiamos escribir: en Windows
                # write_text traduce el salto de linea, el hash no cuadraba y la limpieza no
                # borraba nada. Dejo tres stubs sueltos en el repo la primera vez que corrio.
                creados.append((p, hashlib.sha256(p.read_bytes()).hexdigest()))
            despues = fn()[0]
        finally:
            for p, h in creados:
                # se borra SOLO lo que se creó aquí y SOLO si nadie lo ha tocado
                if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == h:
                    p.unlink()
        final = fn()[0]
        if antes is not False:
            malos.append((nombre, "no estaba ROJO de partida (¿ya cumplida? entonces retírala)"))
        elif despues is not True:
            malos.append((nombre, "con su artefacto puesto NO se pone verde: está roto o mal apuntado"))
        elif final is not False:
            malos.append((nombre, "no vuelve a rojo al quitar el artefacto: no discrimina"))
        else:
            print(f"  🟢 {nombre:24} muta bien (rojo → verde → rojo)")
    for nombre, motivo in malos:
        print(f"  🔴 {nombre:24} {motivo}")
    print()
    # El divisor sale de COMPROBADORES, NO de restar dos longitudes. El 2026-08-23 este
    # resumen decia «-1/-1 verificados» y aun asi salia con 0: `canario-completo` se retiro al
    # cumplirse y su entrada de SIN_MUTACION se quedo, asi que se restaban 27 no-mutables de 26
    # comprobadores. Contar los que REALMENTE se van a mutar no puede dar negativo diga lo que
    # diga SIN_MUTACION — y del fantasma en si avisa
    # tests/test_inv_ejecutan_de_verdad.py::test_los_no_mutables_declarados_existen_de_verdad,
    # porque un numero que se defiende solo tambien deja de denunciar el desorden que lo causo.
    mutables = [n for n in COMPROBADORES if n not in SIN_MUTACION]
    no_mutables = len(COMPROBADORES) - len(mutables)
    # ⚠️ `0/0` NO se imprime como si fuera una nota. Estuvo meses saliendo asi y en un informe se
    # lee como un 100 % — fue el hallazgo del 2026-08-30 y por poco funda una maquina entera para
    # arreglar lo que era, en realidad, una frase mal escrita.
    #
    # Y NO se retira el pase, aunque este vacio: se comprobo el 2026-09-01 mirando su historia.
    # `ARTEFACTOS` tuvo una entrada real —`inv-para-que-el-healthcheck-si-el-tablero`, cuya
    # aceptacion era escribir un documento— y funciono: se planto el fichero, el comprobador se
    # puso verde, se verifico. Luego la promesa se cumplio, se retiro a CUMPLIDAS, y la lista se
    # vacio SOLA. Esta dormida, no muerta: sirve para PROMESAS PENDIENTES cuya aceptacion es un
    # artefacto con nombre, y volvera a llenarse la proxima vez que nazca una.
    #
    # Lo que NO puede hacer es atacar a un comprobador que ya funciona —exige que este ROJO de
    # partida—, y de eso se ocupa `sabotaje-del-cableado`, que le opera por dentro en vez de
    # intentar enganarle por fuera.
    if mutables:
        print(f"  {len(mutables) - len(malos)}/{len(mutables)} promesas pendientes verificadas "
              f"por mutación ({no_mutables} declaradas no mutables).")
    else:
        # Se conserva la forma «N/M verificados por mutación» porque `ronda_de_tableros.py` la
        # busca literalmente para resumir el pase. Lo que cambia es que el 0/0 ya no viaja solo:
        # el significado va PEGADO, en la misma línea, donde no se puede leer sin él.
        print(f"  0/0 verificados por mutación: NO es un 100 %, es que hoy no hay ninguna promesa "
              f"pendiente que mutar ({no_mutables} comprobadores declarados no mutables).")
        print("  La verificación adversarial de los comprobadores vive en `sabotaje-del-cableado`,"
              " que les quita la capacidad de decir que no y exige que la suite lo note.")
    return 1 if malos else 0


def _salida_resistente() -> None:
    """El VEREDICTO no puede depender de si la consola sabe pintar un emoji.

    ⚠️ Medido el 2026-08-21, y costó revertir trabajo correcto. Ralph corrió desde un task de
    Windows —consola cp1252, no UTF-8— y este script REVENTÓ al imprimir el 🟢 con
    `UnicodeEncodeError: charmap codec can't encode '🟢'`. El crash dio código de salida
    distinto de cero, el loop lo leyó como «la aceptación sigue roja» y revirtió un commit que
    estaba PERFECTO.

    O sea: la aceptación se cumplió, y lo que falló fue IMPRIMIRLA. El instrumento tumbando la
    medida — el mismo patrón que el `GIT_DIR` en el vigilante y el campo equivocado en el token.

    `errors="replace"` conserva la codificación de la consola y degrada lo impintable a `?`. Se
    prefiere a forzar UTF-8 porque estos mensajes van llenos de acentos: forzarlo los convertiría
    a todos en basura, y aquí solo se pierde el color del círculo.
    """
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace")
        except Exception:
            pass


def main(argv: list[str]) -> int:
    _salida_resistente()
    if argv and argv[0] == "--verifica":
        # `--verifica <nombre>` selecciona UNO. Antes el nombre se ignoraba y se corria la
        # mutacion entera, y eso rompia en silencio a los contratos que lo citan: pedian
        # verificar SU comprobador y recibian el veredicto de los otros treinta — asi que un
        # rojo ajeno los dejaba imposibles de aprobar para siempre. Cinco tareas se
        # bloquearon por esto el 2026-08-22.
        solo = argv[1] if len(argv) > 1 else None
        if solo is not None and solo not in COMPROBADORES:
            print('desconocida: ' + solo, file=sys.stderr)
            return 2
        if solo is not None and solo in SIN_MUTACION:
            # Pedir verificacion POR MUTACION de algo declarado NO MUTABLE es una contradiccion,
            # y contestarla con 0 es peor que un error: tres contratos citaban
            # `--verifica <nombre>` como su ACEPTACION y habrian salido VERDES para siempre
            # —comprobado el 2026-08-23 caducando una entrada a proposito: el comprobador se
            # ponia rojo y `--verifica` seguia diciendo 0—. Se grita en vez de mentir.
            print("no se puede verificar por mutacion: " + solo + " esta declarado en "
                  "SIN_MUTACION. Para leer su veredicto usa `aceptacion.py " + solo + "`.",
                  file=sys.stderr)
            return 2
        return _verifica(solo)
    nombres = argv or list(COMPROBADORES)
    fallos = mudos = 0
    for n in nombres:
        fn = COMPROBADORES.get(n)
        if fn is None and n in CUMPLIDAS:
            print("  ✅ " + n + " " + CUMPLIDAS[n])
            continue
        if fn is None:
            print(f"desconocida: {n}. Conocidas: {', '.join(COMPROBADORES)}", file=sys.stderr)
            return 2
        try:
            ok, motivo = fn()
        except Exception as e:  # noqa: BLE001 — un comprobador roto es un rojo, no una excepción
            ok, motivo = False, f"el comprobador falló: {type(e).__name__}: {e}"
        print(f"  {MUDO if ok is None else (VERDE if ok else ROJO)} {n:24} {motivo}")
        if ok is None:
            mudos += 1
        else:
            fallos += not ok
    if not argv:
        # Los mudos NO cuentan como cumplidas: no saber es lo contrario de saber que si.
        cola = f", {mudos} sin poder medirse" if mudos else ""
        print()
        print(f"  {len(nombres) - fallos - mudos}/{len(nombres)} promesas cumplidas{cola}.")
    if fallos:
        return 1
    # 3 = NO CONCLUYENTE. El mismo codigo que uso la otra sesion al arreglar el Ralph que
    # salia con EXITO habiendo fallado por dentro: ni es un aprobado, ni es una infraccion.
    return 3 if mudos else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
