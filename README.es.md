# capa-normativa

> **Estado:** congelada en v0.17.0. Se mantiene como portafolio y no recibe cambios.

[![CI](https://github.com/Guille1799/capa-normativa/actions/workflows/ci.yml/badge.svg)](https://github.com/Guille1799/capa-normativa/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10 | 3.12 | 3.14](https://img.shields.io/badge/python-3.10%20%7C%203.12%20%7C%203.14-blue.svg)](https://github.com/Guille1799/capa-normativa/blob/main/.github/workflows/ci.yml)

**Qué es:** Una librería de Python para programas que siguen reglas sacadas de estudios o de normativas.
Lo normal es que esos números estén escritos tal cual en el código y que, al cabo de un tiempo, nadie sepa
de dónde salieron. Aquí el programa los pide —por ejemplo, «¿cuánta proteína debería comer esta persona?»—
y recibe el número, el estudio del que sale y lo fiable que es ese estudio.

**Cómo funciona:** Las reglas viven en su propio fichero, cada una con su fuente y con lo fuerte que es la
evidencia. Al arrancar, la librería revisa todas: si una está mal escrita, el programa no arranca. Y una regla
con evidencia débil no se puede presentar como una recomendación firme.

**Estado:** activo (revisado 2026-10-20).

**Cómo se arranca:** `pip install git+https://github.com/Guille1799/capa-normativa.git@v0.17.0`, o desde un
clon: `pip install -e ".[dev]"` y `python -m pytest -q`.

**Cuaderno:** privado, fuera de este repositorio. Las decisiones de diseño están en `docs/decisiones/`.

**Qué demuestra:** Que se puede hacer que un programa se niegue a funcionar con reglas mal hechas, en vez de
descubrir después que dio un mal consejo.

> **In English.** The rest of this README is in Spanish. Here is what the library does.
>
> **Outside knowledge that governs code, as verifiable data.** For systems whose behaviour
> depends on knowledge that comes from outside them — scientific literature, methodology,
> regulation — and which contradicts itself, changes over time, and applies differently
> depending on the subject.
>
> The code stops holding the numbers. It asks a registry, and gets **the value together with
> where it came from and how strong the evidence is**. Three things follow, and they are
> properties of the type rather than conventions someone has to remember:
>
> 1. **A malformed norm is never constructed.** If the registry does not load, the program
>    does not start — rather than starting and being wrong later.
> 2. **A recommendation resting on weak evidence cannot be phrased as a firm one.** The
>    registry raises instead of returning it.
> 3. **A value that fell back to a default says so**, so a general answer is never mistaken
>    for one computed for this particular subject.
>
> The code block below reads the same in any language. `resolve()` returns the value, the
> evidence behind it, how certain that evidence is, and whether it was a fallback.

**Conocimiento externo que gobierna código, como datos verificables.**

Para sistemas cuyo comportamiento depende de conocimiento que viene de fuera —literatura
científica, metodología, regulación— y que además **se contradice, cambia con el tiempo, y
debe aplicarse distinto según a quién**.

El código deja de contener los números. Se los pide al registro, que devuelve **el valor
junto a su procedencia**. Y una norma mal formada **no se construye**: si el registro no se
construye, el programa no arranca.

```python
from capa_normativa import NormRegistry

NORMS = NormRegistry.load("norms/")           # falla al arrancar si algo está mal

r = NORMS.resolve("watch_threshold", kind="alpha")
r.value        # 25.0
r.evidence     # ('EV-0007', 'EV-0009')
r.certainty    # 'baja'  → nunca podrá ser una recomendación fuerte
r.is_fallback  # False   → hubo rama específica para este sujeto
```

---

# Dos módulos

Un artefacto, dos módulos, y **no se importan entre sí** (verificado por un test que lo comprueba
por AST — una frontera que no se verifica es una frontera que deriva):

| Módulo | Qué hace | Cuándo corre |
|---|---|---|
| **`capa_normativa`** — el registro | los números viven como datos con procedencia y caducidad. **Fail-fast**: si algo está mal, el programa no arranca | en tu proceso, al arrancar |
| **`capa_normativa.vigilante`** — el vigilante | chequeos **deterministas** sobre un repo. **Enumera** en vez de parar en el primer error | en pre-commit, en CI, o a mano |

## `init` — empieza aquí si no tienes registro todavía

```bash
capa-normativa-init norms/            # crea schema.yaml, evidence.yaml y norms.yaml
capa-normativa-validate norms/        # y compruébalo: sale verde tal cual
```

Genera los tres YAML **comentados y válidos**: cargan y resuelven sin tocar nada. Traen **las dos
formas que existen** —una norma constante con evidencia y una ramificada por un atributo del
sujeto— porque con una sola, la primera norma real que ramifique se escribe adivinando.

**Un generador cuya salida no valida es peor que no tenerlo**: la primera experiencia sería un error
en un fichero que te acaba de dar el paquete, y no sabrías si el problema es tuyo o del ejemplo. Hay
un test que lo fija y es el único que no se puede relajar.

- **No sobreescribe.** Si ya hay ficheros sale con `1` y **no toca ninguno** — todo-o-nada, porque un
  registro medio sobrescrito es peor que no haber tocado nada. `--forzar` si de verdad quieres.
- **No trae dominio de nadie.** Los ejemplos son genéricos a propósito (un test lo comprueba): meter
  aquí umbrales de nutrición o de entrenamiento ataría el paquete a su primer inquilino.

Los comentarios explican **por qué** cada campo existe, no solo qué acepta — en particular que
`subject_dimensions` es una **lista cerrada** y que eso es lo único que impide encadenar normas, y
que una `expires` vencida **impide arrancar la aplicación**.

## `emit` — si tu consumidor no es Python

El registro se lee con `load()`+`resolve()` **en proceso Python**. `emit` saca las constantes a
otro lenguaje **con su procedencia**, para el frontend en TypeScript, los umbrales en R, o un
JSON universal.

```bash
capa-normativa-emit norms/ --formato typescript --salida frontend/norms.ts
capa-normativa-emit norms/ --formato r          --salida R/constants.R
capa-normativa-emit norms/ --formato json       --salida build/norms.json
capa-normativa-emit norms/ --formato python     --salida app/norms_gen.py
```

**Y esto es lo que hace que `emit` no sea un problema nuevo:**

```bash
capa-normativa-emit norms/ --formato typescript --salida frontend/norms.ts --check
```

`--check` no escribe: **re-emite y compara**. Si difiere, sale con **1**. Commitea el fichero
generado **y pon `--check` en CI** — es el patrón de `protobuf`, `OpenAPI` y
`kubernetes/hack/verify-codegen.sh`. **Sin `--check`, `emit` añade un artefacto más que puede
derivar, que es exactamente el problema que este paquete existe para impedir.**

Cada valor sale con su unidad, sus IDs de evidencia, su certeza, su fuerza y su caducidad:

```typescript
/** puntos porcentuales de grasa · ev=EV-0113 · certeza=baja · condicional · caduca=2027-01-30 */
export const BIA_MEASUREMENT_ERROR_MARGIN = 3.0 as const;
```

> **Si `emit` solo sacara números, habría reinventado el problema en un sitio nuevo.** Un
> `EA_FLOOR <- 30` generado es el mismo número mágico, con un paso de build de por medio.

**Solo emite las constantes** (las que no ramifican por el sujeto). Una que ramifica no se puede
volcar sin reproducir su tabla de decisión y su hit policy en cada lenguaje, así que **no se
emite y sale en `omitidas` con su motivo** — una ausencia silenciosa haría parecer completo al
fichero generado. En el registro real del primer inquilino, medido el **2026-08-30**: **116 constantes emitidas, 42
omitidas**, cada una con su razón. Y **lo que el registro no serviría tampoco se emite**:
retiradas y bloqueadas quedan fuera, o `emit` sería la puerta de atrás.

## `validate` — comprueba el registro sin arrancar la app, y avisa de lo que va a caducar

```bash
capa-normativa-validate norms/                          # 0 válido · 1 problemas · 2 no se pudo
capa-normativa-validate norms/ --avisa-en 90            # horizonte del aviso (por defecto 60 días)
capa-normativa-validate norms/ --falla-si-caduca-en 30  # para CI: el aviso pasa a ser un GATE
capa-normativa-validate norms/ --json                   # para consumo por máquina
```

**No es `load()` con otro nombre.** Cubre dos huecos que `load()` deja, y ninguno es cosmético.

`validate` llama al mismo validador que `load()` (no reimplementa ninguna comprobación), enumera los errores por norma en vez de parar en el primero, y avisa antes de que caduque una norma `vigente`, porque una caducada hace que `load()` falle y la aplicación no arranque ese día. Caducar pronto es un aviso, no un error, hasta que pones `--falla-si-caduca-en`. Solo cuentan para el gate las normas que emiten valor: una `retirada` o `bloqueada` caducada se avisa pero no falla. El razonamiento y lo que encontró en su primera corrida están en [el registro de decisiones](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.es.md).

## El vigilante — empieza por aquí si solo quieres los chequeos

No necesita el registro. Funciona en cualquier repo, incluso sin un solo `.yaml`.

```bash
capa-normativa-vigilante <ruta>                      # todos los detectores
capa-normativa-vigilante <ruta> --detector sintaxis  # uno solo
capa-normativa-vigilante <dir-de-md> --detector punteros --tambien ../otro/docs
capa-normativa-vigilante <ruta> --json               # salida para consumo por máquina
```

**Contrato de salida**, porque el consumidor previsto es un agente sin contexto:

| Código | Significa | Qué hacer |
|---|---|---|
| **0** | limpio | nada |
| **1** | hay hallazgos | arreglarlos: cada hallazgo **dice qué hacer** |
| **2** | no se pudo ejecutar | investigar: «falló» y «encontró cosas» exigen reacciones opuestas |

### Los detectores

| Código | Caza | Nota |
|---|---|---|
| **`SYN001`** | un `.py` versionado que no parsea | encontró un `SyntaxError` de **dos meses** que ningún otro mecanismo había visto |
| **`PTR001`** | un puntero `§N.M` que no resuelve | no comprueba que la sección *diga* lo atribuido —eso no es automatizable—: comprueba que **exista**. Recorre el árbol **en profundidad** (ver el aviso de abajo) |
| **`SEC001`** | una credencial con forma reconocible en un fichero versionado | escanea **todo** lo versionado, informes incluidos. El hallazgo **nunca contiene el secreto**. `# nosec` al final de la línea lo suprime |
| **`TRI001`-`TRI007`** | el **trinquete**: una deuda declarada que solo puede decrecer | es API, no subcomando: necesita tu baseline y tu extractor. Ver abajo |
| **`SEM001`** | una constante cuyo **nombre** dice `..._CAP` y resuelve una norma con `semantics: suelo` (o al revés) | es API: necesita el mapa `slug → semantics` de **tu** registro. Ver abajo |

### `SEM001`, `PTR001`

`SEM001` necesita un mapa `slug → semantics` sacado de **tu** registro; el vigilante no lee el formato del registro. Sin mapa devuelve `[]`, así que comprueba con un test que el mapa llega lleno (`assert len(mapa) >= N`). Exige una palabra semántica en el nombre de la constante (`_CAP`, suelo) **y** la polaridad contraria declarada en la norma; `_MIN` y `_MAX` a secas no están en el vocabulario a propósito. Los slugs que no estén en el mapa se ignoran.

```python
from capa_normativa.vigilante import revisar_semantica

# El mapa sale de TU registro en una línea. Se pasa (no se lee) para que el vigilante
# no conozca el formato del registro: la frontera entre los dos módulos es del paquete.
mapa = {s: NORMS.norma(s).semantics for s in NORMS.slugs()}
for h in revisar_semantica("backend", mapa):
    print(h)
```

`PTR001` recorre el árbol en profundidad y cuenta las cabeceras de los subdirectorios como destinos válidos. Las referencias a secciones de otros documentos (`DMN §10.3`) salen colgantes salvo que pongas delante el nombre del documento en MAYÚSCULAS o declares su corpus con `--tambien`. Nunca adivina qué es tuyo.

### El trinquete

Un gate absoluto sale rojo el día 1 y **se desactiva**. El trinquete se calibra sobre el estado
actual y solo prohíbe empeorar, así que entra en un repo con deuda sin bloquearlo. Y no muere de
fatiga: no pide atención por evento, pide que un número no suba.

```python
from capa_normativa.vigilante import Trinquete

t = Trinquete("tests/const_baseline.json", tope=206,
              vocabulario={"norma", "tecnica", "mundo", "clasificador"},
              que_migrar_a="engine/norms/norms.yaml")

for h in t.revisar(mi_extractor_de_constantes()):
    print(h)          # cada uno con su código estable y su arreglo
```

El **extractor y el vocabulario son tuyos**: este módulo no sabe qué constantes tiene tu dominio.
Comprueba seis cosas, y **cada una salió de un fallo real**: entradas nuevas · valores cambiados sin
cambiar el nombre · **entradas obsoletas** (una entrada que ya no existe es un *permiso de
reentrada*: sin esta comprobación, lo migrado se puede volver a escribir a mano sin que nada se
queje) · el tope superado · entradas sin explicar por qué siguen ahí · y **el tope flojo**, porque un
tope por encima del recuento real es decoración.

Lo que **no** puede hacer, y el mensaje lo dice en vez de esconderlo: distinguir *«la deuda creció»*
de *«el instrumento dejó de estar ciego»*. Eso es intención, y la intención no se calcula.

### Cablearlo a un pre-commit

```bash
#!/bin/sh
capa-normativa-vigilante . --detector sintaxis --detector secretos || exit 1
```

⚠️ **Los hooks locales son cortesía: la copia que de verdad puede bloquear es la de CI.** Un
pre-commit se salta con `--no-verify` y no existe en el clon de nadie más.

### Por qué determinista y no un LLM

Un detector que oscila **es otra respuesta viva más**: empeora el problema que viene a resolver. Y no
cuesta tokens, así que sigue funcionando cuando el presupuesto baja. Los módulos del vigilante tienen
un test que verifica por AST que **no importan nada de red** — la ley se mecaniza, no se confía.

---

## Estados ilegales que no se pueden construir

Cada uno corresponde a un modo de fallo real y observado:

| No se construye si… | Evita |
|---|---|
| `strength: vinculante` con certeza débil | tratar como dogma lo que la evidencia no sostiene |
| certeza débil sin fecha de caducidad | que lo frágil se quede para siempre |
| una norma vigente está **caducada** | que "revisar esto algún día" nunca llegue |
| una rama no cita evidencia | números sin procedencia |
| se cita evidencia **inexistente** | punteros colgantes |
| **falta la rama del sujeto desconocido** | **especificar solo para quien tienes delante** |
| dos normas comparten identificador | colisiones silenciosas entre documentos |
| hay contradicción declarada sin resolución | recoger conflictos y no adjudicarlos nunca |
| una norma retirada se intenta leer | el comentario fósil que sobrevive a su supersesión |
| se cuela lógica en una condición | convertir esto en un motor de reglas |
| **dos ramas matchean al mismo sujeto** | que el orden del fichero decida el valor |
| **una norma ramifica por otra norma** | **encadenar reglas por la puerta de atrás** |
| **dos rangos solapan** (`">=40"` y `">=60"`) | que un sujeto de 70 se lleve el valor de la banda equivocada |
| **un rango está vacío** (`"[5,3]"`) | una rama muerta que cae al comodín sin avisar |
| **una clave no se reconoce** (`valeu:`, `certainy:`) | que lo escrito y lo que hace el registro no coincidan |
| **un `status` no se reconoce** (`vigent:`) | que una errata desactive la caducidad en silencio |
| **un puntero apunta a una norma inexistente** | mandar al lector a algo que no está |
| una norma **bloqueada** se intenta leer | resolver un conflicto a escondidas, por orden de fichero |
| **una norma declara más certeza de la que sostiene su evidencia** | **que la escala de certeza sea decorativa** |
| dos entradas de evidencia comparten `id` | colisiones en la capa que nunca se borra |
| una cita antigua se marca como reciente | citar un clásico sin decir que lo es |
| **se PREGUNTA por una dimensión no declarada** | **que una errata del llamante caiga al comodín en silencio** |
| hay **dos** ramas del sujeto desconocido | que el orden del fichero decida el valor por defecto |

## Lo que NO hace, a propósito

- **No ejecuta lógica.** Devuelve un valor y de dónde sale.
- **No encadena normas.** El encadenamiento lo hace el código llamante, donde se depura.

Es la diferencia con un motor de reglas. Veinte años de experiencia documentada muestran que
esos sistemas fracasan justo ahí: cuando las reglas dependen unas de otras aparecen
prioridades, bucles y una depuración imposible, y los equipos acaban volviendo a código plano.
Aquí la lógica se queda en tu lenguaje; solo salen **los valores y su respaldo**.

Desde la **v0.2.0** eso no es una promesa sino una comprobación — ver `subject_dimensions`.

## Expresividad, deliberadamente pobre

Una condición solo puede ser **comodín**, **igualdad simple** o **rango numérico**
(`">=100"`, `"[10,100)"`), **sobre una dimensión declarada del sujeto**. Nada más — ni
disyunciones, ni composición, ni orden de evaluación. El límite **está en el código**, no en
la documentación: intentar colar un operador falla.

Claves que importan al escribir normas (la historia de cada una, en [el registro de decisiones](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.es.md)):

- `schema.yaml` declara la lista cerrada `subject_dimensions: [kind, mode, size]`; una clave de `when` fuera de ella, o una llamada a `resolve()` con una dimensión no declarada, falla.
- Los rangos no pueden solaparse ni estar vacíos; como mucho una rama de sujeto desconocido por norma; se rechazan las claves desconocidas y los valores desconocidos de `status` o `strength`; `replaced_by` debe apuntar a una norma real (`[]` significa que no hay sustituta).
- `status: bloqueada` con `blocking:` (motivo, evidencia en conflicto) hace que `resolve()` lance `BlockedNormError`; sus ramas pueden solaparse porque son los candidatos.
- Comprobaciones opcionales de evidencia: declara `evidence_certainty_field`, `evidence_year_field`, `evidence_recent_field` y `recency_horizon` en `schema.yaml` y una norma no podrá declarar más certeza que su mejor fuente.
- `strength: precautorio` exige el texto `precaution:` y rechaza la certeza fuerte. Los consumidores usan `norm.is_binding`, nunca `strength == "vinculante"`.
- `resolve()` devuelve copias, y `0`, `False` y `""` cuentan como valores, no como dato ausente.

## Ausencia de respaldo, declarada

La mayoría de las constantes de un sistema real no tienen fuente. Si el registro las
rechazara, se quedarían escondidas en el código — el problema de partida. Así que pueden
entrar con `certainty: sin_respaldo`, a cambio de **decir de dónde salieron**:

```yaml
certainty: sin_respaldo
provenance_note: >
  Nadie sabe de dónde salió. Estaba en el código sin cita ni comentario.
```

*"Nadie lo sabe"* es una respuesta válida y mucho más útil que el silencio. Y por estar bajo
el umbral de certeza débil, hereda gratis: no puede ser vinculante y **caduca sí o sí**.

> El objetivo no es que todo tenga evidencia. Es que **la ausencia de evidencia sea visible,
> caduque, y no gobierne como si fuera dogma**.

### …y declarada POR RAMA (v0.14.0)

Hasta aquí eso era todo-o-nada **a nivel de norma**, así que *"esta rama está respaldada y
esta otra es convención"* no se podía escribir: la norma mixta tenía que mentir en un sentido
u otro — inflar la certeza de la rama sin respaldo, o borrar el respaldo real de la otra.

```yaml
certainty: sin_respaldo          # = la de su rama MÁS DÉBIL
branches:
  - when: {mode: alfa}
    value: 3
    certainty: moderada
    evidence: [EV-A]
  - when: {mode: any}
    value: 9
    certainty: sin_respaldo
    provenance_note: convención del motor — es lo que el código hace hoy, sin fuente
```

Y donde se paga es en `resolve()`: **la certeza y la procedencia que recibes son las de la
rama que contestó**, no las de la norma.

Tres reglas lo sujetan, para que el campo nuevo no sea una etiqueta libre:

- **Cada rama responde de SU evidencia.** La comprobación de que nadie afirma más de lo que
  sostiene su fuente miraba la **unión** de todas las ramas, o sea la mejor fuente de la
  norma entera — así que una rama que solo citaba una fuente floja viajaba con la certeza que
  sostiene la fuente de su hermana. Ahora se mira rama a rama.
- **La certeza de la norma es la de su rama más débil**, y se comprueba que la declarada
  coincide. Sigue escrita a mano en vez de calcularse: es lo que lee un humano en el diff, y
  lo que hay que impedir no es que exista — es que mienta.
- **`strength` NO se parte.** El consumidor lee `norm.is_binding` sin saber qué rama le
  contestó, así que una norma vinculante con una rama sin respaldo obligaría a obedecer un
  número que no sostiene nadie. Si una banda del sujeto sí puede obligar y otra no, **son dos
  normas con `when` disjuntos**, una declarando `null` donde gobierna la otra.

## Gobierno del dato: de dónde sale cada valor

Es la misma disciplina que el gobierno del dato pide a los datos de un sistema de IA, aplicada a
las reglas de un programa: cada número dice de dónde sale, qué supone y cuándo hay que volver a
mirarlo.

- **Linaje.** `resolve()` no devuelve un número suelto: devuelve el valor, la evidencia que lo
  respalda (`evidence`), lo fuerte que es (`certainty`) y si contestó una rama específica o el
  comodín (`is_fallback`). Cada entrada de evidencia cita su fuente y lo que dice literalmente.
- **Supuestos declarados.** Un número sin fuente entra con `certainty: sin_respaldo` y una
  `provenance_note` que dice de dónde salió. Lo débil caduca: una norma bajo el umbral de
  certeza débil exige `expires`, y al pasar esa fecha el registro no carga.
- **Huecos visibles.** Lo que no tiene respaldo queda marcado como tal, rama a rama, en vez de
  esconderse en el código.

Por ejemplo, la norma mixta de los tests (`tests/test_procedencia_por_rama.py`):

```yaml
- slug: mixta
  title: una rama respaldada, otra convención
  status: vigente
  strength: condicional
  certainty: sin_respaldo          # la de su rama más débil
  expires: "2030-01-01"            # obligatoria: es débil
  branches:
    - when: {mode: alfa}
      value: 3
      evidence: [EV-A]             # «Autor A 2021»: «vale 3 en modo alfa»
      certainty: moderada
    - when: {mode: any}
      value: 9
      certainty: sin_respaldo
      provenance_note: "convención del motor: es lo que hacía el código, sin fuente"
```

Cruzada con el art. 10.2 del [Reglamento (UE) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
(Reglamento de IA), que pide prácticas de gobierno del dato sobre:

| Art. 10(2) | En la norma |
|---|---|
| (b) «data collection processes and the origin of data» | `evidence: [EV-A]` y la cita de esa entrada |
| (d) «the formulation of assumptions, in particular with respect to the information that the data are supposed to measure and represent» | la `provenance_note` de la rama sin fuente |
| (h) «the identification of relevant data gaps or shortcomings that prevent compliance with this Regulation, and how those gaps and shortcomings can be addressed» | `certainty: sin_respaldo` en la rama y en la norma, y `expires`, que obliga a revisarla |

**Límite.** Es una analogía, no una aplicación: capa-normativa no es una herramienta de
cumplimiento del Reglamento ni gobierna datos de entrenamiento. Su vocabulario de certeza
viene de GRADE y sus normas suelen ser de nutrición o entrenamiento. Lo que comparte con el
art. 10 es la disciplina: que cada valor diga de dónde sale.

## Estructura

**El registro** lee tres ficheros del directorio que le pases:

- `schema.yaml` — la escala de certeza y las dimensiones del sujeto, **declaradas, no
  cableadas**: cada dominio usa las suyas.
- `evidence.yaml` — lo que dicen las fuentes. **Append-only.** No gobierna nada directamente.
- `norms.yaml` — lo que *tu* sistema hace. Es lo único que el código puede citar.

**El vigilante** no lee nada de eso: se le pasa una ruta y trabaja sobre lo que git conoce.

## Correr los tests

```bash
git clone https://github.com/Guille1799/capa-normativa.git
cd capa-normativa
pip install -e ".[dev]"
python -m pytest -q
```

Algunos tests comprueban cosas propias de la máquina del autor y dicen por qué se saltan. La CI corre la suite en Python 3.10, 3.12 y 3.14 (el porqué de cada una, en `.github/workflows/ci.yml`) y pasa el vigilante sobre este repositorio.

## Instalación

```bash
pip install git+https://github.com/Guille1799/capa-normativa.git@v0.17.0
```

Instala las dos cosas: el registro (`from capa_normativa import NormRegistry`) y el comando
`capa-normativa-vigilante`.

> ⚠️ **No instales `v0.10.0`.** Hasta el 2026-08-14 este bloque fijaba ese tag, que es anterior a
> **SEC001** (añadido en `v0.13.0`) y arrastra el bug de recorrido descrito más arriba: **solo miraba
> el primer nivel** del árbol. La verificación en entorno limpio del 2026-08-11 era real, pero se hizo
> **sobre ese tag antiguo** — se conserva la nota porque el método vale, no la versión.

<details>
<summary>Sin instalar nada, desde un clon</summary>

```bash
PYTHONPATH=src python -m capa_normativa.vigilante.cli <ruta> --detector sintaxis
```
</details>

## Actualizar

Los cambios incompatibles y las notas por versión (v0.1.0 a v0.14.0) están en [el registro de decisiones](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.es.md). No instales `v0.10.0`: es anterior a `SEC001` y su `PTR001` solo miraba el primer nivel del árbol.

## Origen

Extraído de un sistema de prescripción de entrenamiento y nutrición donde el mismo parámetro
se re-decidía en cada sesión de trabajo, y donde los valores tendían a quedar ajustados al
único usuario que había. Ambos problemas resultaron ser el mismo: **una contradicción entre
fuentes que se resuelve eligiendo un número produce un sistema hecho a medida de una persona;
resolverla ramificando produce uno que sirve para cualquiera.**

MIT.
