"""El aviso de CI lenta: rojo cuando la última corrida en verde tarda mucho más que las suyas, y nada más.

Contrato: ROJO con un frenazo de verdad (más de FACTOR veces la mediana y más de MARGEN_S segundos), nombrando el
repo y el workflow; VERDE con el ruido de un job corto, con las corridas rojas (no miden la suite) y sin historia
(se informa); MUDO cuando GitHub no contesta. Fallo creíble que lo tumba: comparar con la cola incluida, contar
las corridas rojas, o confundir «no pude preguntar» con «va a su ritmo».
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

GUION = Path(__file__).resolve().parents[1] / "scripts" / "aceptaciones" / "ci_sin_frenazo.py"


def _modulo():
    spec = importlib.util.spec_from_file_location("frenazo_bajo_prueba", str(GUION))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M = _modulo()


def _fila(seg: float, conclusion="success", wf="CI", cola=0):
    """Una corrida de `gh run list` que tardo `seg` segundos, tras `cola` segundos esperando runner."""
    return {"status": "completed", "conclusion": conclusion, "workflowName": wf,
            "createdAt": "2026-10-23T10:00:00Z",
            "startedAt": f"2026-10-23T10:{cola // 60:02d}:{cola % 60:02d}Z",
            "updatedAt": f"2026-10-23T1{(cola + seg) // 3600}:{(cola + seg) % 3600 // 60:02d}:{(cola + seg) % 60:02d}Z"}


HISTORIA = [_fila(90) for _ in range(6)]
CASOS = [
    # (filas, la mas nueva primero; frenazo esperado)
    ([_fila(181)] + HISTORIA, True),                       # el caso real del 2026-10-23: 2x y +91 s
    ([_fila(130)] + HISTORIA, False),                      # 1,44x: por debajo del factor
    ([_fila(40)] + [_fila(20) for _ in range(6)], False),  # 2x pero +20 s: ruido de un job corto
    ([_fila(100, cola=900)] + HISTORIA, False),            # 15 min de cola no son la suite
    ([_fila(900, conclusion="failure")] + HISTORIA, False),  # una roja no mide la suite (la ve el hermano)
    ([_fila(181)] + [_fila(90) for _ in range(4)], False),   # 4 anteriores: sin historia, se informa
]


@pytest.mark.parametrize("filas,frenazo", CASOS)
def test_frenazo_solo_cuando_tarda_mucho_mas_que_las_suyas(filas, frenazo):
    malos, cortos = M.frenazos("repo", filas)
    assert bool(malos) == frenazo, (malos, cortos)
    if frenazo:
        assert "repo/CI" in malos[0] and "181 s" in malos[0]


def test_los_tres_colores_del_tablero(monkeypatch, tmp_path):
    repo = tmp_path / "uno"
    monkeypatch.setattr(M, "publicos", lambda: [repo])
    monkeypatch.setattr(M, "_corridas", lambda r: [_fila(181)] + HISTORIA)
    ok, msg = M.ci_sin_frenazo()
    assert ok is False and "uno/CI" in msg
    monkeypatch.setattr(M, "_corridas", lambda r: HISTORIA)
    assert M.ci_sin_frenazo()[0] is True

    def no_contesta(r):
        raise M.NoSePudoMirar("sin red")
    monkeypatch.setattr(M, "_corridas", no_contesta)
    ok, msg = M.ci_sin_frenazo()
    assert ok is None and "NO es" in msg
