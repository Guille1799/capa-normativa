# Por qué es así

Razonamiento y fallos medidos que salieron del README el 2026-10-31. El README dice cómo funciona el paquete y cómo se cambia; este fichero guarda el porqué de cada regla, con la versión y el fallo que la produjo. El texto es el del README en esa fecha.

## validate: por qué existe y qué encontró

#### ① Una norma caducada es una caída de producción, y nada la anunciaba

Una norma `vigente` cuya `expires` ya pasó **hace que `load()` lance**: el día que caduca, **la
aplicación no arranca**. Ese diseño es deliberado —es la mitad *«niégate a servir lo rancio»* del
modelo de gettext— pero sin aviso previo es una mina: el mecanismo que te protege de la información
vieja se manifiesta como un despliegue que falla un martes, sin relación aparente con nada que
hayas tocado.

**`--avisa-en` es la otra mitad**, y `--falla-si-caduca-en` la convierte en un gate de CI. Caducar
pronto **no** es un error —si lo fuera, alguien apagaría el aviso—, así que sale en verde con
advertencia hasta que tú decidas lo contrario.

El gate mira **solo a las normas que EMITEN** (v0.16.1). Una `retirada` o `bloqueada` vencida se
sigue reportando —una fecha muerta en el YAML miente a quien la lee— pero no lo falla: no emite
valor, así que su caducidad no puede tirar nada. Hasta la v0.16.0 sí lo fallaba, y eso ponía un
gate rojo por un no-motivo: en una norma que no emite, la fecha que manda es la de `retirement`,
y ponerle además un `expires` solo duplica esa fecha donde no gobierna nada.

#### ② `load()` para en el primer error; quien escribe YAML quiere los siete

Mismo reparto que entre el registro y el vigilante: el registro **para** porque su trabajo es no
arrancar; esto **enumera** porque su trabajo es que alguien arregle un fichero.

Se enumeran los errores **por norma**, que son independientes. Los de `schema.yaml` y de la
evidencia **no**, y es deliberado: todo lo demás depende de ellos, así que seguir tras un esquema
roto produce una cascada de errores derivados que oculta el único que importa.

> ⚠️ **No reimplementa ninguna comprobación**: llama al mismo validador que `load()`. Dos
> validadores que se pretenden equivalentes divergen, y entonces `validate` diría verde sobre un
> registro que no arranca — peor que no tenerlo. Un test lo comprueba por AST.

#### Lo que encontró en su primera corrida

Contra el registro real del primer inquilino, y sin arrancar su aplicación:

```
✗ [working_sets_by_mode] rama #0 viaja con certainty='baja' pero la MEJOR evidencia
  que ELLA cita es 'muy_baja'.
```

Una rama que **se presentaba como más fiable que su única fuente**, heredando certeza de la rama de
al lado. Habría impedido arrancar la app al actualizar el paquete. Eso es exactamente el caso de
uso: enterarse antes, y sin levantar nada.


## SEM001: la migración correcta al número equivocado

#### `SEM001` — la migración correcta al número equivocado

Es el detector más joven (`v0.13.0`) y nace de un fallo **medido**, no imaginado.

Migrando una constante llamada `_PLANNED_LOAD_CARB_GKG_CAP` —un **tope** de carbohidrato extra— la
herramienta de triaje la propuso como candidata a la norma `carb_floor_g_per_kg_ffm`, que es un
**suelo** diario. Los dos valían `1.5`, y la candidatura era razonable: mismo valor, y los nombres
comparten la palabra `CARB`. Lo único que lo impidió fue leer el comentario del sitio.

Después se midió qué habría pasado sin leerlo. Se hizo la migración equivocada con el ritual
completo y se corrió el gate del proyecto:

```
2634 passed, 1 skipped, 1 xfailed
```

**Verde.** Y se entiende: todo el arnés comprueba que el **valor** no cambie, y el valor era `1.5`
antes y `1.5` después. **Nada miraba el significado.** El error habría quedado permanente e
invisible — un techo funcionando como piso, con procedencia falsa y aspecto de estar resuelto.

Peor: la condición que lo hace posible —que los dos números coincidan— es exactamente la condición
que hace que un triaje por valor te lo proponga. **No es un fallo raro: es el modo de fallo natural
de este trabajo.**


## SEM001: cómo se mantiene callado y qué no cubre


**Cómo se mantiene callado.** Exige **dos** condiciones a la vez: que el nombre traiga una palabra
de polaridad *semántica*, y que la norma declare la contraria. Medido en su día sobre un backend real de 81 normas,
daba **0 hallazgos** — y encuentra el caso de arriba en cuanto se introduce. Un slug que no esté en tu
mapa se **ignora en silencio**, así que puedes pasar un mapa parcial sin generar ruido.

`_MIN` y `_MAX` desnudos **no** están en el vocabulario, y es deliberado: en el proyecto de origen
esa misma tentación marcaba el 100 % de las constantes, porque casi siempre son tamaños de muestra
(`_MIN_READINGS`). Un señalizador que dispara para todo no señaliza nada.

> ⚠️ **Lo que NO cubre, y conviene tenerlo claro para no confundirlo con cobertura:** dos
> constantes que responden preguntas distintas cuando **ninguna** se llama tope ni suelo — cuatro
> dosis de proteína (pre-entreno, post-entreno, pre-sueño…) son todas «gramos de proteína» y para
> esto son invisibles. Ahí el único defensor sigue siendo **leer el comentario del sitio**. Este
> detector tapa **una** clase de fallo: la que se pudo hacer determinista.

> ⚠️ **Sin mapa devuelve `[]`.** Es el no-op silencioso, así que **comprueba con un test que tu
> mapa llega lleno** (`assert len(mapa) >= N`). Un gate que no encuentra sus datos pasa en verde
> sin haber mirado nada, y ese es el modo de fallo que este paquete existe para impedir.


## PTR001: qué cuenta como «el corpus»

#### ⚠️ Sobre `PTR001`: qué cuenta como «el corpus»

**Recorre el directorio en profundidad** (excluyendo `node_modules`, `venv`, `.git` y similares),
y las cabeceras de los subdirectorios **también** cuentan como destino válido.

> **En la `v0.10.0` NO recorría**: solo miraba el primer nivel. Sobre un `docs/` con
> subcarpetas decía **«limpio, 0 hallazgos»** y salía con **0** mientras había **8 punteros
> colgantes** una carpeta más abajo. Un falso negativo es la peor forma de fallo para un
> detector: da confianza. **Si usas la `0.10.0`, actualiza.**
>
> Lo encontró un agente sin contexto adoptando el paquete con solo este README — no los tests
> del propio detector, cuyos corpus eran todos de un nivel. *La forma del test copiaba la forma
> del bug.*

Y una consecuencia que conviene saber: al recorrer en profundidad aparecen **referencias a
secciones de documentos ajenos** (una especificación, un estándar) escritas sin prefijo. Eso sale
como colgante y es un falso positivo legítimo. Dos salidas: poner el documento delante en
MAYÚSCULAS (`DMN §10.3`), o declarar su corpus con `--tambien`. **El detector no adivina qué es
tuyo: se lo dices.**


## Expresividad, deliberadamente pobre: la historia por versión (v0.2.0 a v0.8.0)

#### `subject_dimensions` — por qué existe (v0.2.0)

`schema.yaml` declara la lista **cerrada** de atributos del sujeto por los que se puede
ramificar:

```yaml
subject_dimensions: [kind, mode, size]
```

Sin ella, *"una norma no puede referenciar a otra"* se cumplía por disciplina y no por
construcción: el registro comprobaba la **forma** de la condición, pero no podía ver su
**semántica**. Para el parser, `{otra_norma: ">=0.30"}` era un rango perfectamente válido —
y pasaba. Se encontró usando el registro en producción, buscándolo a propósito; se coló al
primer intento.

De regalo, caza las **erratas de dimensión**, que eran el peor modo de fallo posible: una
clave mal escrita no matchea nunca, así que caía al fallback **en silencio** y devolvía el
valor por defecto sin que nada fallara.

> **Breaking respecto a v0.1.0**, y deliberadamente: hacerlo opcional habría dejado el
> agujero abierto por defecto, que es la forma exacta de tener un límite que no impide nada.
> Migrar es una línea — la unión de las claves `when` que ya usas.

#### Solapamiento entre rangos (v0.3.0)

Hasta la v0.2.0, *"dos ramas no pueden matchear al mismo sujeto"* se comprobaba comparando
**conjuntos de pares**: detectaba igualdad y subsunción, pero dos rangos son literales
distintos y convivían tan tranquilos. Con un eje partido en bandas eso no es un aviso que
falta, es la **respuesta equivocada en silencio**:

```yaml
- when: {age_band: ">=40"}   # master
- when: {age_band: ">=60"}   # adulto mayor   ← nunca se alcanzaba
```

Un sujeto de 70 se llevaba el valor de la primera rama del fichero. Ahora la pregunta que se
hace el parser es la que de verdad importa —**¿existe algún sujeto que cumpla las dos
ramas?**— resuelta con aritmética de intervalos sobre la gramática de rangos. Dos condiciones
sobre dimensiones distintas no se estorban; el choque solo puede venir de las claves
compartidas.

Se rechaza también el **rango vacío** (`"[5,3]"`, `"(4,4)"`): una rama que no puede matchear
nunca cae al comodín y devuelve un valor plausible que no es el suyo.

No es breaking: si tus rangos ya eran disjuntos, no cambia nada. Si no lo eran, tenías un bug.

#### Claves desconocidas (v0.4.0)

El parser aceptaba cualquier clave que no entendiera y la **descartaba en silencio**. Se
encontró intentando poner `certainty` en una **rama**: se aceptaba, se tiraba, y `resolve()`
seguía devolviendo la certeza de la norma — quien la escribió creía haber ramificado la
confianza y no había hecho nada.

El caso peor era una errata en `value`:

```yaml
- when: {kind: alpha}
  valeu: 55.0          # la norma CARGABA y emitía None
```

…indistinguible de un `value: null` deliberado. Ahora ninguna de las dos construye, y el
mensaje sugiere la clave correcta.

**Limitación declarada:** dentro de `adjudication` y `retirement` las claves siguen siendo
libres. Son metadatos de prosa —quién adjudicó, con qué conflicto, por qué— y no gobiernan lo
que el registro emite, así que una errata ahí es cosmética.

No es breaking: solo rechaza claves que ya se estaban ignorando.

#### Estados y punteros reales (v0.5.0)

Tres agujeros de la misma familia — *lo que declaras tiene que ser de verdad*:

**`status` solo admite valores conocidos.** No es pulcritud: la caducidad se comprobaba
`if status == "vigente"`, así que una errata la **desactivaba**. `status: vigent` con una
fecha pasada cargaba y seguía emitiendo.

**Los punteros apuntan a algo que existe.** `retirement.replaced_by` no se validaba, y el
daño no era pasivo: el error de retirada **compone su mensaje con el puntero** y se lo
enseña al lector como si fuera ayuda (`→ usa: norma_que_no_existe`). Ahora
`replaced_by: []` sí es válido —*"no hay sustituto"* es una respuesta— pero tiene que estar
escrito; antes el mensaje lo sugería y lo rechazaba a la vez.

**`bloqueada` existe de verdad.** Una norma con evidencia en conflicto y sin adjudicar
**se niega a emitir**:

```yaml
status: bloqueada
blocking:
  reason: dos fuentes dan cortes distintos y nadie ha adjudicado
  conflicting_evidence: [EV-001, EV-002]
```

```python
NORMS.resolve("mi_umbral", kind="alpha")   # BlockedNormError, con el motivo dentro
```

Emitir ahí sería resolver el conflicto a escondidas, eligiendo por orden de fichero. Una
norma **tiene valor o está explícitamente bloqueada, nunca ambigua**.

Sus ramas **sí** pueden solaparse, y no es una excepción sino la semántica: son las
candidatas en conflicto. Exigirle ramas disjuntas sería pedirle que estuviera adjudicada,
que es justo lo que declara no estar. Tampoco se le exige caducidad: en una norma que no
emite, caducar no significa nada.

No es breaking: `bloqueada` es nueva, y los otros dos solo rechazan lo que ya estaba roto.

#### La capa ① evidencia, por fin verificada (v0.6.0)

Durante cinco versiones el parser comprobó **solo los IDs** de la evidencia. Todo lo demás
—qué dice la fuente, de qué año es, cuánto de fiable— entraba sin que nadie lo mirara.

Lo grave era esto: **la certeza de una norma era autodeclarada**. R1 impide que algo
`vinculante` tenga certeza débil… y bastaba escribir `alta` a mano para saltárselo, aunque
toda la evidencia citada fuese la más floja de la escala. La escala entera era decorativa.

```yaml
## schema.yaml — todo opcional. El registro no sabe cómo se llaman TUS campos.
evidence_certainty_field: certeza
evidence_year_field: anio
evidence_recent_field: reciente
recency_horizon: 2018
```

Con eso declarado: una norma no puede afirmar más de lo que sostiene su mejor fuente, dos
entradas no pueden compartir `id`, y una cita antigua no puede marcarse como reciente
—citar un clásico está bien, disfrazarlo no—.

**Opt-in de verdad**: sin declarar los campos, el comportamiento es el de la v0.5.0.

#### La otra mitad del contrato: `resolve()` (v0.7.0)

Seis versiones protegiendo lo que se **escribe** en el YAML. Nadie miraba qué pasa cuando el
código **pregunta** — y ahí estaba la mitad del contrato sin cubrir:

```python
NORMS.resolve("pain_threshold", tisue="tendon")   # errata del llamante
```

…se ignoraba en silencio y caía al comodín. Es la misma errata que `subject_dimensions`
cerró del otro lado, y **peor**: en el fichero la escribes una vez, pero una llamada mal
escrita puede estar en cualquiera de los treinta sitios que consultan el registro. En una
norma de bandas el comodín significa *"no hay dato"*, así que la errata convierte una señal
real en silencio.

Con ella, tres más de la misma familia:

- **`0` ya no es "dato ausente".** `missing` se calculaba por veracidad, así que un cero, un
  `False` o una cadena vacía contaban como *"no me lo has dado"*. Un cero es un valor.
- **El registro entrega copias, no sus tripas.** `value` y `matched` eran referencias: un
  `.append()` de quien preguntaba cambiaba la norma para todos. Era la negación literal de
  *"solo hay una copia"*.
- **Como mucho UNA rama del sujeto desconocido.** Con dos, gana la última del fichero — el
  orden decidiendo el valor, justo en el punto ciego que la regla anti-solapamiento se dejó
  al excluir las ramas comodín *"porque solapan por definición"*. Las normas `bloqueada`
  quedan fuera: sus ramas **son** las candidatas en conflicto.

Lo único que puede requerir un cambio es lo primero — y si falla, ahí tenías un bug.

#### Obligar por PRECAUCIÓN, y una afirmación que no afirma (v0.8.0)

Dos huecos que aparecieron migrando reglas de seguridad reales.

**`strength: precautorio`.** Hasta aquí una norma obligaba (`vinculante`) o no
(`condicional`), y *"nada vinculante con certeza débil"* lo impedía cuando la evidencia era
floja. En general acierta. Pero deja fuera un caso que existe:

> Un veto **precautorio** obliga *precisamente porque* la evidencia es débil. No obliga
> porque sepamos que hace daño: obliga porque **no sabemos que sea seguro**.

Con dos valores, esas reglas había que escribirlas `condicional` mientras el código las
aplicaba a rajatabla — el registro describiendo mal lo que el sistema hace, y justo en
seguridad. Ahora se declaran, a cambio de decir **de qué protegen**:

```yaml
strength: precautorio
certainty: baja
precaution: >
  Impacto excéntrico alto sobre un tendón ya cargado por carrera y déficit.
  No hay evidencia de que sea seguro a esta densidad; el veto no espera a tenerla.
```

Para que no sea la puerta de atrás de la regla anterior, `precautorio` **exige** ese campo y
**rechaza la certeza fuerte**: si la evidencia sostiene la regla, es `vinculante`, y decirlo
así informa más. Y `strength` pasa a ser vocabulario cerrado — hasta ahora solo se comparaba
contra el literal `"vinculante"`, así que `vinculnte` degradaba una norma obligatoria a
sugerencia en silencio.

Los consumidores no deberían conocer el vocabulario: usa **`norm.is_binding`**. Todo
`if strength == "vinculante"` escrito antes de la v0.8.0 dejó de ser correcto al aparecer
`precautorio`, y falla **hacia el lado malo** — tratando un veto de seguridad como una
sugerencia.

**Una evidencia `sin_respaldo` se rechaza donde está.** Antes se aceptaba y reventaba después,
en la norma que la citara, culpando a la norma. Y no había salida: si la cita no puede
declararse `sin_respaldo`, y si declara más se salta la regla de la certeza. La entrada era
inutilizable por construcción y nada lo decía. Si un número no tiene fuente, va en la NORMA
(`certainty: sin_respaldo` + `provenance_note`), sin entrada de evidencia.


## Lo que este repo tiene además, y el saboteador

### Y lo que este repo tiene además, porque hacía falta para sostenerlo

Un registro de conocimiento externo no vale nada si nadie comprueba que sigue diciendo la verdad. Así que dentro
de este repositorio viven también **dos piezas que no son la librería**, y que gobiernan los siete tableros de
aceptación de una casa de cinco proyectos:

- **`scripts/ronda_de_tableros.py` — la ronda.** Cada mañana ejecuta el tablero de aceptación de **cada uno de los
  siete repositorios y árboles de trabajo**, cada uno en un proceso aparte con su propio intérprete, para que un
  tablero que revienta no se lleve a los otros seis. Deja un informe legible, uno para máquinas, y treinta rondas
  de historial. **Avisa en el CAMBIO de estado, no cada día**: un aviso que se repite idéntico se aprende a
  ignorar, y eso ya había pasado aquí (diecinueve avisos iguales seguidos). Su código de salida dice si **la
  ronda** corrió, no si los tableros están verdes — si saliera con error por cada rojo, la tarea aparecería
  fallando todas las mañanas y su resultado dejaría de significar nada.
- **`scripts/aceptaciones/censo_de_guardianes.py` — el censo.** Enumera todo lo que arranca solo en la máquina
  —hooks, tareas programadas, pre-commits, tableros— y exige que cada uno declare **qué se rompe si muere**, con
  un mínimo de longitud, porque por debajo de eso no cabe una consecuencia. La lista **se deduce de las fuentes
  vivas**, no se mantiene a mano: quien se olvida de mirar es el mismo que se olvidó de apuntar, así que instalar
  una tarea nueva pone el censo rojo por su cuenta.

Las dos existen por el mismo fallo, y tiene fecha: **algo que corría solo dejó de correr y nadie se enteró en 41
días.** De ahí sale la regla que comparten con el vigilante de este paquete: *un mecanismo que solo funciona si
alguien se acuerda de mirarlo no es un mecanismo.*


## Migrar, versión a versión

### Migrar

**De v0.13.0 a v0.14.0** — el YAML **no necesita cambios**: sin campos por rama, cada rama
hereda la certeza de la norma y todo significa lo mismo. Dos cosas que sí pueden morder:

1. La regla de la certeza pasa a mirarse **por rama**, así que puede rechazar una norma que
   antes cargaba: aquella cuya rama floja viajaba con la certeza de la evidencia de su
   hermana. No es daño colateral — es una inflación real que nadie veía. Medido en el primer
   inquilino: **1 norma de 74**, y estaba `vigente` resolviendo en producción.
2. `Resolution.certainty` es ahora la de **la rama**. Para una norma que no use los campos
   nuevos es idéntica; si adoptas la procedencia por rama, cambia a propósito — hacia arriba
   en la rama respaldada y hacia abajo en la que no.

**De v0.7.0 a v0.8.0** — dos cosas. (1) Si tu `evidence.yaml` tiene entradas con la certeza
más baja de tu escala, bórralas: no eran citables. (2) Busca `strength ==` en tu código y
cámbialo por `norm.is_binding`, o `precautorio` te pasará por delante como si no obligara.

**De v0.6.0 a v0.7.0** — comprueba tus LLAMADAS: `resolve()` ya no acepta kwargs que no
sean dimensiones declaradas. Si alguna falla, ahí tenías una errata que caía al comodín.

**De v0.5.0 a v0.6.0** — nada que hacer. R15 es opt-in: sin declarar los campos de tu
evidencia en `schema.yaml`, no comprueba nada.

**De v0.4.0 a v0.5.0** — nada que hacer. R14 solo rechaza estados y punteros que ya estaban rotos.

**De v0.3.0 a v0.4.0** — nada que hacer. R13 solo rechaza claves que ya se ignoraban.

**De v0.2.0 a v0.3.0** — nada que hacer. R12 solo rechaza rangos que ya estaban mal.

**De v0.1.0 a v0.2.0** — una línea en `schema.yaml`. Si el registro no arranca, el mensaje
dice qué falta:

```yaml
subject_dimensions: [las, claves, de, tus, when]
```

Si al declararlas descubres que una es el nombre de otra norma, eso **era** el bug: resuelve
las dos por separado y compón el resultado en tu código.
