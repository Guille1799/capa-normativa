"""La última corrida de CI de cada repo público no puede tardar mucho más que las suyas de siempre.

## Por qué existe, 2026-10-23

Es la tercera capa de la propuesta de tests que le llegó a G (las otras dos son la regla G-32 con las skills
`test-audit` y `test-performance`, y el hook `test_por_caso`): **un aviso cuando el job de tests tarda bastante
más que su media**. Una suite que engorda no falla: va tardando un poco más cada vez, y nadie lo ve hasta que
espera diez minutos a una CI que tardaba dos. Este comprobador lo pone en el sitio que sí se mira, junto a su
hermano `ci_de_los_publicos_en_verde.py`, del que reutiliza la lista de repos públicos.

## Qué mide, y qué no

Por repo y por workflow: la duración de la **última corrida en verde** (de `startedAt` a `updatedAt`, sin la
cola) frente a la **mediana de las anteriores en verde** del mismo workflow. ROJO si tarda más de `FACTOR`
veces la mediana **y** además más de `MARGEN_S` segundos por encima: lo primero sin lo segundo es ruido de un
job corto (40 s → 70 s no es un frenazo). Las corridas rojas no cuentan: su duración no dice nada de la suite,
y que estén rojas ya lo dice el hermano.

Con menos de `MINIMO` corridas anteriores en verde no hay «de siempre» con qué comparar: se informa, no es
rojo. Si no se puede preguntar a GitHub, es MUDO (exit 3), nunca verde — la misma trampa prohibida que el hermano.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("escaparate_para_frenazo", str(AQUI / "escaparate_con_guarda.py"))
_hermano = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hermano)
NoSePudoMirar = _hermano.NoSePudoMirar
publicos = _hermano.publicos

FACTOR = 1.5     # tantas veces la mediana
MARGEN_S = 60    # y al menos tantos segundos por encima
MINIMO = 5       # corridas anteriores en verde para tener con qué comparar
VENTANA = 30     # corridas que se piden a GitHub por repo


def _segundos(fila: dict) -> float | None:
    try:
        ini = datetime.fromisoformat(fila["startedAt"].replace("Z", "+00:00"))
        fin = datetime.fromisoformat(fila["updatedAt"].replace("Z", "+00:00"))
    except (KeyError, AttributeError, ValueError):
        return None
    return (fin - ini).total_seconds()


def _corridas(repo: Path) -> list[dict]:
    r = subprocess.run(
        ["gh", "run", "list", "--limit", str(VENTANA), "--json",
         "conclusion,status,workflowName,startedAt,updatedAt,createdAt"],
        cwd=str(repo), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=180, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise NoSePudoMirar(f"gh no contesta en {repo.name}: {r.stderr.strip()[:90]}")
    try:
        return json.loads(r.stdout or "[]")
    except json.JSONDecodeError as e:
        raise NoSePudoMirar(f"respuesta de gh ilegible para {repo.name}: {e}") from e


def frenazos(nombre: str, filas: list[dict]) -> tuple[list[str], list[str]]:
    """(frenazos, sin_historia) de un repo. Las filas vienen de `gh run list`, la mas nueva primero."""
    por_workflow: dict[str, list[float]] = {}
    for f in filas:
        if f.get("status") == "completed" and f.get("conclusion") == "success":
            s = _segundos(f)
            if s is not None:
                por_workflow.setdefault(f.get("workflowName") or "?", []).append(s)
    malos, cortos = [], []
    for wf, dur in por_workflow.items():
        ultima, antes = dur[0], dur[1:]
        if len(antes) < MINIMO:
            cortos.append(f"{nombre}/{wf} ({len(antes)} anteriores)")
            continue
        med = statistics.median(antes)
        if ultima > FACTOR * med and ultima - med > MARGEN_S:
            malos.append(f"{nombre}/{wf}: {ultima:.0f} s frente a {med:.0f} s de mediana "
                         f"({ultima / med:.1f}x, +{ultima - med:.0f} s)")
    return malos, cortos


def ci_sin_frenazo() -> tuple[bool | None, str]:
    """VERDE / ROJO / MUDO (`None`)."""
    try:
        pubs = publicos()
    except NoSePudoMirar as e:
        return None, f"no se pudo mirar ({e}). Eso NO es «la CI va a su ritmo»."
    except OSError as e:
        return None, f"no se pudo ni enumerar los repos ({type(e).__name__}: {e})."
    if not pubs:
        return False, "cero repos publicos detectados: sospechoso, no limpio"
    malos, cortos = [], []
    for repo in pubs:
        try:
            m, c = frenazos(repo.name, _corridas(repo))
        except NoSePudoMirar as e:
            return None, f"no se pudo preguntar ({e}). Eso NO es «la CI va a su ritmo»."
        except OSError as e:
            return None, f"no se pudo lanzar gh ({type(e).__name__}: {e})."
        malos += m
        cortos += c
    cola = f" (aparte, sin historia para comparar: {', '.join(cortos)})" if cortos else ""
    if malos:
        return False, ("la ultima CI en verde tarda bastante mas que las suyas: " + "; ".join(malos)
                       + ". Skill test-performance para buscar la causa" + cola)
    return True, f"la CI de los {len(pubs)} repos publicos va a su ritmo de siempre" + cola


if __name__ == "__main__":
    ok, msg = ci_sin_frenazo()
    print(("MUDO: " if ok is None else "VERDE: " if ok else "ROJO: ") + msg)
    sys.exit(3 if ok is None else 0 if ok else 1)
