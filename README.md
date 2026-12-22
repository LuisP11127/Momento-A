# Momento-A
Criptomonedas a punto de subir la MA(7)

Scanner de **todas las criptomonedas de Binance (spot y futuros USDT-M perpetuos)**, en
velas de **1D** por defecto. Busca monedas en un momento muy bajista cuya vela empieza a
tomar fuerza y quiere cambiar la tendencia.

**Web:** https://luisp11127.github.io/Momento-A/

## Qué filtra

Con MA(7), MA(25) y MA(99) (medias móviles simples sobre el cierre, igual que las del
gráfico de Binance), un par aparece si su vela cumple:

| Condición | Por defecto | Filtro en la web | En la línea de comandos / workflow |
|---|---|---|---|
| Tendencia muy bajista: **MA(7) < MA(25) < MA(99)** | sí | **No exigir MA25 < MA99** | `--sin-ma99` exige solo MA(7) < MA(25) |
| **La MA(7) sigue por debajo de la MA(25)** (todavía no hay cruce) | siempre | — | — |
| La vela está **muy cerca o por encima de la MA(7)**: precio ≥ MA(7) − 2 % | 2 % | **Margen bajo MA7** | `--tolerancia 1` |
| Límite de cuánto puede estar por encima de la MA(7) | sin límite | **Máx. sobre MA7** | `--max-encima 5` |
| La vela toma fuerza: **vela verde** (precio > apertura) | sí | **Incluir velas rojas** | `--permitir-roja` |
| Volumen mínimo en las últimas 24 h | 0 | **Vol. mín. 24h** | `--volumen-min 1000000` |
| Vela evaluada | la vela en curso | **Vela cerrada** | `--vela-cerrada` |
| Temporalidad de las velas | **1D** | **Velas** (al escanear) | `--intervalo 4h` |

Por defecto se evalúa la **vela en curso** (las medias incluyen el precio actual, como en el
gráfico en vivo). La vela diaria de Binance abre a las 00:00 UTC.

Se ignoran los pares que no están en negociación, las stablecoins (USDC, FDUSD...), las
acciones tokenizadas de Binance (bStocks) y, en futuros, los contratos trimestrales y los que
no son criptomonedas (índices como BTCDOM). Los pares con menos de 99 velas (listados hace
poco) no se pueden evaluar porque no tienen MA(99).

## Versión web (en el navegador)

La web es el escáner completo en una sola página: pulsas **Escanear** y aparecen las monedas
con sus gráficos. Las peticiones a Binance salen **desde tu navegador y tu conexión**, así que
no hace falta ningún servidor ni que Binance acepte las IP de GitHub.

- **Escanear:** mercado (spot y futuros, solo spot o solo futuros) y velas (1D por defecto).
  Cada petición a Binance tiene un tiempo máximo y se reintenta si no responde o da error; las
  que siguen fallando se reintentan al final, y el aviso dice cuántos pares no respondieron. Todo
  lo que la página pide a Binance comparte el límite de peticiones por minuto, y si hay que
  esperar, la barra lo dice con los segundos que faltan. El escaneo solo baja el gráfico
  completo de la temporalidad escaneada; las demás se piden al ver cada tarjeta.
- **Filtros:** margen bajo la MA7, máximo sobre la MA7, volumen mínimo en 24 h, no exigir
  MA25 < MA99, incluir velas rojas y vela cerrada (los criterios de la tabla de arriba). La
  lista **se actualiza al momento mientras escribes**, sin volver a escanear: el escaneo
  guarda todas las monedas con MA(7) < MA(25) y los filtros eligen entre ellas. **Restablecer**
  vuelve a los valores por defecto, y la página recuerda los filtros para la próxima vez.
- **Acumulación: velas entre ± X % durante al menos N días** (casilla para activarlo). Deja solo
  las monedas que, justo antes de la vela evaluada (la que toma fuerza), tuvieron al menos N
  velas seguidas que subieron o bajaron como mucho un X % de la apertura al cierre. Por
  ejemplo, con 4 % y 5 días: una moneda con velas de +3,5 %, −3 %, +1 %, −0,5 % y +2 % pasa; si
  una de esas velas fue de +9 %, no. Se suma a los demás filtros, la tarjeta dice cuántas velas
  lleva acumulando y el gráfico sombrea esas velas. Con velas que no son 1D cuenta velas en vez
  de días.
- Una **tarjeta por moneda** con su gráfico de velas y las tres medias con los colores de
  Binance (MA(7) amarillo, MA(25) rosa, MA(99) morado), la variación de la vela, cuánto está
  sobre la MA(7), cuánto le falta a la MA(7) para cruzar la MA(25), las velas seguidas sobre
  la MA(7) y el volumen.
- **Estrella** (☆ junto a ampliar, y al lado del nombre en el gráfico a pantalla completa): fija
  la moneda. En **Seguimiento** sale la primera de su día; si la moneda no se había guardado
  (escaneo sin **Guardar en seguimiento**), se añade con su precio del escaneo. La estrella va
  **solo en el día de ese escaneo**: si GNS salió el 13 y el 15 y le pones la estrella en el
  escaneo del 15, la tiene el 15 y el 13 queda igual. Se guarda como el resto del seguimiento
  (navegador y GitHub).
- **Giro 72** (en pruebas): el **índice de giro v1** de la moneda, de 0 a 100, en los escaneos
  con velas 1D (ver [Índice de giro](#índice-de-giro-en-pruebas)). Compara cada moneda que cumple
  los filtros con las demás del escaneo en cuatro señales; al pasar el ratón (o en el gráfico a
  pantalla completa) se ve cuánto vale cada una. Se guarda en el seguimiento con la moneda. Es
  una prueba: no es una señal de compra.
- **Cumple en** marca en qué temporalidades (2h, 4h, 8h, 12h y 1D) se cumple también la
  condición.
- Filtros **Todos / Spot / Futuros / No repetidas** (cada moneda una vez; si está en los dos
  mercados se queda la de spot), **Orden** (vela más fuerte, más cerca del cruce MA7/MA25, más
  pegadas a la MA7, más bajistas, volumen o variación 24h, índice de giro, símbolo) y **Buscar moneda**.
- **Gráfico: 15m … 1D … 1W** cambia la temporalidad de todos los gráficos (por defecto 1D) y
  pide a Binance las velas del momento. **Tamaño S / M / L** cambia el tamaño de las tarjetas.
- En la cuadrícula, la rueda del ratón desplaza la página. Al pulsar una tarjeta (o su botón
  de ampliar) el gráfico se abre a **pantalla completa**:
  - **la rueda del ratón o el pellizco acercan y alejan**, y arrastrando te mueves en el tiempo;
  - **todo el historial del par**: se abre con las 1000 velas más recientes y, al llegar al borde
    izquierdo, carga las anteriores hasta la primera vela que tiene Binance; debajo del gráfico
    se ve desde qué fecha hay velas;
  - botones `−` / `+` y «ver todo el historial», que carga todo lo que falte y lo encuadra (teclas
    `-`, `+` y `0`);
  - al pasar el ratón se ven apertura, máximo, mínimo, cierre, la **variación de la vela** (de la
    apertura al cierre) y el valor de cada media; sin el ratón encima, los de la última vela;
  - las barras de volumen llevan su **MA(5)** (amarilla) y su **MA(25)** (rosa), como en Binance, y la
    leyenda dice el volumen de la vela y el de las dos medias;
  - al acercar el gráfico (unas 45 velas a la vista o menos), cada vela lleva su variación encima
    si sube y debajo si baja;
  - selector de temporalidad propio (un punto marca dónde también se cumple la condición);
  - `←` / `→` pasan a la moneda anterior o siguiente y `Esc` cierra;
  - enlace directo al par en Binance.
- **Cargar informe** (o arrastrar un archivo a la página) abre el `.html` o el `.json` que
  genera el workflow **Scanner** o la línea de comandos. Un informe solo trae las monedas que
  cumplían sus criterios, así que ahí los filtros empiezan en esos criterios y solo pueden
  quitar monedas.

### Seguimiento

Cada escaneo (con **Guardar en seguimiento** marcado) guarda las monedas que cumplen los
filtros en ese momento, con su precio, en un apartado **«Seguimiento 1 de octubre»**, **«Seguimiento 2 de
octubre»**… Si escaneas varias veces el mismo día, se añaden las monedas nuevas y cada una
conserva el primer precio del día.

Además, el workflow **Escaneo diario** escanea **cada día a las 16:00 UTC** (11:00 en Lima) sin que
tengas la página abierta y guarda lo que encuentra en el mismo seguimiento, con su índice de giro y
su libro de órdenes (ver [Escaneo diario](#escaneo-diario)).

Cada apartado es **la vela diaria de Binance**: cambia a las **00:00 UTC**, cuando abre la vela
nueva, y se nombra con la fecha en que abre en tu hora, igual que la muestra Binance con tu
zona horaria. En Lima (UTC−5) la vela abre a las **7:00 pm**:

| Escaneo (hora de Lima) | Vela de Binance | Apartado |
|---|---|---|
| 1 de octubre, 2:39 pm | abrió el 30 de septiembre a las 7:00 pm | «Seguimiento 30 de septiembre» |
| 1 de octubre, 7:30 pm | abrió el 1 de octubre a las 7:00 pm | «Seguimiento 1 de octubre» |
| 2 de octubre, 8:00 am | sigue la del 1 de octubre | «Seguimiento 1 de octubre» |

Los gráficos y las horas se muestran en tu zona horaria, como en Binance.

En la pestaña **Seguimiento**:

- un apartado por día (el más reciente abierto) con estas columnas:

  | Columna | Qué es |
  |---|---|
  | **Moneda** | con su estrella y su mercado |
  | **Precio 5 oct** | el precio de seguimiento: el de la moneda al escanear (fijo); el título lleva la fecha del día |
  | **Precio actual** | el de Binance ahora, actualizado cada minuto |
  | **Mínimo** | el precio más bajo **desde el escaneo**, con su % frente al precio de seguimiento |
  | **Máximo** | el precio más alto **desde el escaneo**, con su % frente al precio de seguimiento |
  | **Rumbo al 50** | cuántos días tardó el máximo en llegar a **+50 %** sobre el precio de seguimiento, y la fecha (por ejemplo, «3 días · 8 oct»); esa fila se pinta de verde. «—» mientras no llegue |
  | **Variación** | precio actual frente al precio de seguimiento |
  | **Escaneo** | hora del escaneo y temporalidad |

  y un resumen: media, cuántas suben y bajan, la mejor, la peor, cuántas tienen estrella y
  cuántas llegaron al +50 %. El
  mínimo y el máximo salen de las velas de Binance desde el minuto del escaneo (el precio de
  seguimiento también cuenta) y se recalculan cada 5 minutos y con **Actualizar precios** (solo
  se piden las velas nuevas);
- las monedas con **estrella** van primero en su día; la estrella se pone o se quita en la
  propia fila;
- botón **Llegaron al +50%** (junto a **Por día**): una sección con las monedas de todos los días
  cuyo máximo llegó a +50 % sobre su precio de seguimiento, con el día de cada una, cuántos días
  tardó y la media. Cada moneda sale **una vez, en su día más antiguo**; si le pusiste estrella
  en otro día, ese día también sale, aunque se repita. Arriba van las que tienen estrella y
  debajo el resto. No borra ni cambia nada
  de los días: **Por día** vuelve a la vista de siempre, y la página recuerda la última elegida.
  Para esta sección se calculan el mínimo y el máximo de las monedas de todos los días (la
  primera vez tarda un poco más; después solo se piden las velas nuevas);
- filtros **Todos / Spot / Futuros / No repetidas** y orden por subida, bajada, mayor máximo,
  peor mínimo, rumbo al 50 (las que llegaron antes), moneda u orden del escaneo;
- al pulsar una moneda se abre su gráfico (1D por defecto) con una línea en el precio del
  seguimiento y una flecha en la vela de ese día; su estrella, al lado del nombre, es la de ese día;
- **Borrar** quita un día.

**Dónde se guarda.** Siempre en el navegador donde escaneas. Para tenerlo también en el
repositorio, y verlo igual en el móvil y en el ordenador, pulsa **Guardar también en GitHub**
y pega una clave de GitHub (*fine-grained token*) creada en
<https://github.com/settings/personal-access-tokens/new> con:

- **Repository access → Only select repositories →** este repositorio;
- **Permissions → Repository permissions → Contents → Read and write**.

La clave se guarda solo en ese navegador y solo se envía a GitHub. Cada día queda como un
archivo `docs/seguimiento/AAAA-MM-DD.json`, y el workflow **Web** los une en
`seguimiento.json` al publicar la página (en otros dispositivos aparece en un minuto). Lo que
escaneas sin conexión con GitHub se sube al conectarlo. Las estrellas se suben unos segundos
después del último cambio, en un solo guardado, y si un escaneo repetido no cambia nada no se
crea ningún commit.

**Hasta cuándo se guarda.** En el repositorio, **para siempre**: cada día es un archivo que
solo se borra con **Borrar**. GitHub no los caduca, y a unos 20 KB por día el repositorio tardaría
más de cien años en llegar a sus límites. El navegador guarda una copia de hasta unos 2,5 MB (meses
de escaneos); si se llena, olvida primero los días más antiguos que ya están en GitHub, que se
siguen viendo desde allí. Sin GitHub conectado, esa copia del navegador es la única, así que
borrar los datos del navegador la borra. La clave de GitHub caduca en la fecha que elegiste al
crearla: entonces la página avisa de que no es válida o ha caducado, sigue guardando en el
navegador y lo sube todo al conectar una clave nueva.

## Workflows de GitHub

| Workflow | Qué hace | Cuándo |
|---|---|---|
| **Scanner** | Pasa los tests y hace un escaneo real desde los servidores de GitHub. Resultado en el resumen de la ejecución e informe con los gráficos (`.html`, `.json`, `.csv`) en **Artifacts → momento-a**. | A mano en **Actions → Scanner → Run workflow** (con los filtros como opciones), y en cada pull request y cada cambio en `main`. |
| **Web** | Publica la web en GitHub Pages con la lista de acciones tokenizadas al día y el seguimiento guardado en el repositorio. | En cada cambio en `main`, una vez al día y a mano. |
| **Indicador** | Prueba el índice de giro con el historial del seguimiento (ver abajo). Informe en el resumen de la ejecución y datos de cada moneda en **Artifacts → indicador**. | Cada lunes y a mano en **Actions → Indicador → Run workflow**. |
| **Escaneo diario** | Escanea con los filtros de `escaneo-diario.json` y guarda las monedas en el seguimiento, como la web (ver abajo). Después vuelve a publicar la web. | Cada día a las 16:00 UTC (lo lanza el Worker de Cloudflare reloj-momento-b) y a mano en **Actions → Escaneo diario → Run workflow**. |

Para que **Web** publique la página, GitHub Pages tiene que estar activado con
**Settings → Pages → Build and deployment → Source: GitHub Actions**.

Los servidores de GitHub están en EE. UU., donde Binance bloquea `api.binance.com` y
`fapi.binance.com` (error 451). El scanner lo detecta y pasa solo a `data-api.binance.vision`
(spot) y `www.binance.com` (futuros), que sirven los mismos datos públicos; lo indica en el
resultado.

### Escaneo diario

`.github/workflows/escaneo-diario.yml` escanea spot y futuros cada día a las **16:00 UTC** (11:00 en
Lima) desde los servidores de GitHub y guarda las monedas que cumplen los filtros en
`docs/seguimiento/`, igual que la web con **Guardar en seguimiento**:

- el día es el de la vela diaria en la hora de Lima, como en la web;
- cada moneda lleva su precio y la hora del escaneo, su índice de giro (con velas 1D) y la foto de su
  libro de órdenes;
- si ese día ya la habías guardado tú, se queda la tuya (su primer precio del día); si guardas a la
  vez desde la web, se juntan las dos.

**Filtros:** están en `escaneo-diario.json`, en la raíz del repositorio. Primero escanea con los
**principales** y, si dan menos de `minimo_monedas` (10), vuelve a escanear con los de **respaldo** y
guarda esos. De las que salen, guarda como máximo `maximo_monedas` (100) **monedas distintas**, las
primeras según `orden`; si una está en spot y en futuros, guarda solo la de futuros:

| Filtro | Principal | Respaldo |
|---|---|---|
| Margen bajo la MA7 | 0 % | 0 % |
| Máximo sobre la MA7 | sin límite | sin límite |
| Volumen mínimo | 0 | 0 |
| Exigir MA25 < MA99 | sí | no |
| Incluir velas rojas | sí | no |
| Vela cerrada | no | no |
| Acumulación | desactivada | desactivada |

Las monedas se guardan ordenadas por **rango** (`orden`: el recorrido de la vela del día, de mínimo a
máximo, de mayor a menor). En la simulación de 2023 a 2026, esta lista llega a +50 % en 10 días un
4,3 % de las veces (3,7 % con acumulación y máximo +10 %) y las 10 primeras por rango, un 9,5 %. El
rango mide movimiento, no dirección: esas monedas también caen −20 % más a menudo y la ganancia por
operación no mejora, así que sirve para reunir candidatas, no como regla de compra. Con el tope de 100
monedas distintas (medido en 2024-2026) quedan de media 47 al día, el 5,7 % llega a +50 % y se conserva el
76 % de las que llegan (el 64 % en los días con más de 100).

Para cambiarlos, edita ese archivo en GitHub (lápiz → **Commit changes**). Los nombres son los de los
filtros de la web: `tolerancia` (margen bajo la MA7), `max_encima` (`null` = sin límite), `min_volumen`, `ma99` (exigir
MA25 < MA99), `verde` (`false` = incluir velas rojas), `cerrada`, `acumulacion`, `acum_pct` y
`acum_dias`. `orden` acepta los mismos valores que `--orden` y `maximo_monedas` en `0` quita el tope. El resumen de cada ejecución dice qué filtros usó.

**Quién lo lanza.** GitHub retrasa horas los workflows programados y a veces se salta días (entre
el 25 de noviembre y el 7 de diciembre de 2026 arrancaron entre 2 y 21 horas tarde; el del 7 llegó
el 8 a las 04:46 UTC, ya en la vela siguiente, y el día 6 se quedó sin escaneo). Por eso lo lanza el Worker de Cloudflare **reloj-momento-b** a las 16:00 UTC, el mismo que lanza
el escaneo de Momento-B (el plan gratuito de Cloudflare solo permite 5 Cron Triggers): pide a GitHub
que ejecute el workflow ya, y GitHub lo arranca en segundos. Usa el secreto `GITHUB_TOKEN`, una
clave fine-grained de GitHub con acceso a Momento-B y Momento-A y el permiso **Actions: Read and
write**. Su página (https://reloj-momento-b.marcaoficialf.workers.dev) dice si la clave está puesta
y si da acceso a cada repositorio. El horario de GitHub queda de reserva: si un día el reloj no lo lanzó, escanea con
retraso, pero solo si aún es la misma vela (antes de las 24:00 UTC).

Desde la línea de comandos es `python -m momento_a --escaneo-diario escaneo-diario.json --seguimiento docs/seguimiento`.

## Índice de giro (en pruebas)

`momento_a/giro.py` estudia qué señales anuncian un cambio de tendencia, con las monedas que el
escáner guardó en el seguimiento. Para cada una calcula las señales **tal como estaban en el
momento del escaneo** (la vela del día se rehace con las velas de 1 hora anteriores, sin mirar lo
que pasó después):

- precio y medias: distancia a la MA7, MA25 y MA99, pendiente de la MA7, RSI y su divergencia,
  mínimo más alto, caída desde el máximo de 30 días, rango de 7 días;
- volumen: volumen relativo de 24 h, volumen de velas verdes frente a rojas, OBV;
- flujo comprador: qué parte del volumen fueron compras a mercado (dato de cada vela de Binance),
  su delta acumulado y la «acumulación» (el delta sube mientras el precio baja);
- futuros: interés abierto, financiación y ratio long/short de cuentas (Binance guarda unos 30
  días).

Después mide si la moneda **subió +20 % antes de caer −10 %** en 7 días (y el máximo a 3 y 7
días) y, para cada señal, cuánto separa las que subieron de las que no dentro de su día de escaneo
(AUC) y si separa igual las que cayeron (entonces mide volatilidad, no giro).

```bash
python -m momento_a.giro docs/seguimiento --salida informe-giro   # o el workflow «Indicador»
```

### Índice v1

La primera prueba (19 de octubre de 2026, 171 monedas) dejó cuatro señales que separaban las
monedas que subieron +20 % antes de caer −10 % sin confundirse con las que solo se movían mucho:

| Señal | Cuenta a favor | AUC |
|---|---|---|
| Mínimo más alto: el mínimo de los 5 últimos días frente al de los 15 anteriores | que sea más alto | 0,71 |
| Ratio long/short de cuentas (futuros; también para la moneda de spot si tiene contrato) | más largos | 0,66 |
| Acumulación: más compras que ventas a mercado en 7 días con el precio de 7 días bajando | que la haya | 0,62 |
| Compras a mercado de 24 h frente a las de 7 días | que bajen | 0,65 |

El índice v1 ordena cada señal entre las monedas del escaneo que cumplen los filtros (0 la peor,
1 la mejor) y hace la media de las que tenga la moneda: de 0 a 100. La web lo calcula al escanear
con velas 1D (pide las velas de 1 hora y el ratio long/short de esas monedas) y lo guarda en el
seguimiento con las cuatro señales; `INDEX_V1` en `giro.py` es la misma cuenta.

Cada señal por separado funcionó, pero juntas aún no se pudieron comprobar: el workflow
**Indicador** las vuelve a medir **cada lunes**, sobre todo con los días que no se usaron para
elegirlas (desde el 12 de octubre de 2026), y con el índice que guardó la web. El informe dice
cuántas monedas faltan hasta poder medirlo.

### Libro de órdenes (se guarda para probarlo)

Binance no guarda el historial del libro de órdenes, así que no se puede probar con los escaneos
pasados. Desde ahora, cada escaneo con **Guardar en seguimiento** guarda con cada moneda que cumple
los filtros una foto del libro (spot o futuros, según la moneda):

- USDT en órdenes de compra y de venta a ±1, 2 y 5 % del precio medio (`compras_1`, `ventas_1`…);
  una banda solo se guarda si el libro descargado llega hasta su borde;
- el spread;
- la orden más grande de cada lado a menos del 5 % y a qué distancia está (`muro_compra`,
  `muro_venta`).

No cuenta en el índice ni se ve en la página. El workflow **Indicador** lo convierte en señales
(qué parte de las órdenes son de compra, qué muro es mayor, el spread y cuánto hay en el libro
frente al volumen de 24 h) y las prueba como las demás cuando hay al menos 15 monedas con resultado;
el informe dice desde cuándo y en cuántas monedas se ha guardado. Si alguna señal funciona, entrará
en un índice v2. Es una sola foto en el momento del escaneo y los muros grandes a veces se retiran
antes de ejecutarse, así que puede que no sirva: para saberlo se guarda.

## Línea de comandos

Necesitas Python 3.9 o superior.

```bash
pip install -r requirements.txt
python -m momento_a
```

Ejemplo de salida:

```
Velas 1D · vela en curso · 2026-10-01 18:40 UTC · 1017 pares (SPOT 492, FUT 525)
Criterios: MA7 < MA25 < MA99 · precio ≥ MA7 −2% · vela verde
Coincidencias: 4

MERCADO  PAR             PRECIO  VELA %  RANGO %  vs MA7 %  MA7/MA25 %  vs MA99 %  VELAS≥MA7  VOL 24H (USDT)
-------  ------------  --------  ------  -------  --------  ----------  ---------  ---------  --------------
FUT      1000PEPEUSDT  0.008800   +7.32     9.10     +3.53       -8.88     -32.34          1          840.0M
SPOT     SOLUSDT       136.0000   +3.66     5.42     +0.51       -9.22     -34.64          1          312.0M
FUT      SOLUSDT       136.0000   +3.66     5.38     +0.51       -9.22     -34.64          1            2.1B
SPOT     ARBUSDT         0.4180   +1.95     4.87     -0.91       -9.38     -35.71          0           45.0M
```

(Los números del ejemplo son ilustrativos.)

| Columna | Significado |
|---|---|
| VELA % | Variación de la vela evaluada (precio actual frente a la apertura). Es la "fuerza". |
| RANGO % | Recorrido de la vela evaluada, del mínimo al máximo. |
| vs MA7 % | Distancia del precio a la MA(7). Negativo = todavía debajo, positivo = ya encima. |
| MA7/MA25 % | Distancia de la MA(7) a la MA(25). Siempre negativa; cuanto más cerca de 0, más cerca del cruce alcista. |
| vs MA99 % | Distancia del precio a la MA(99). Cuanto más negativa, más bajista es la tendencia. |
| VELAS≥MA7 | Velas seguidas cerrando sobre la MA(7). `1` = la cruza en esta vela; `0` = aún está justo debajo. |
| VOL 24H | Volumen de las últimas 24 h, en la moneda de cotización. |

### Opciones útiles

```bash
# Solo futuros, ordenado por lo cerca que está la MA(7) de cruzar la MA(25)
python -m momento_a --mercado futuros --orden cruce

# Velas de 4h en vez de 1D
python -m momento_a --intervalo 4h

# Solo spot, más estricto (máximo 1 % por debajo de la MA7 y no más de 5 % por encima)
python -m momento_a --mercado spot --tolerancia 1 --max-encima 5

# Filtrar monedas con poco volumen y guardar los resultados
python -m momento_a --volumen-min 5000000 --csv resultados.csv

# Informe con los gráficos (ábrelo en el navegador) y el mismo informe en JSON
python -m momento_a --html informe.html --json informe.json

# Ver todas las opciones
python -m momento_a --help
```

Órdenes disponibles (`--orden`): `fuerza` (por defecto, la vela más fuerte primero), `rango` (la vela
con más recorrido, de mínimo a máximo; el informe HTML la abre por fuerza), `cruce`
(MA(7) más cerca de la MA(25)), `ma7` (las más pegadas a la MA(7)), `bajista` (las más
alejadas por debajo de la MA(99)), `volumen` y `variacion` (de las últimas 24 h) y `simbolo`.

El CSV es la tabla con los valores de MA(7), MA(25) y MA(99) y el enlace al par en Binance. El
JSON y el HTML llevan además las velas de cada moneda en 2h, 4h, 8h, 12h y 1D para los
gráficos, y se abren en la web con **Cargar informe**.

Para regenerar la web en local: `python -m momento_a.web sitio` (escribe `sitio/index.html`).

### Problemas de conexión

- **HTTP 451**: Binance bloquea su API desde algunos países; el scanner pasa solo a las
  direcciones alternativas (ver [Workflows de GitHub](#workflows-de-github)).
- **HTTP 418 / 429**: demasiadas peticiones. El scanner espera y reintenta solo; si vuelve a
  pasar, baja las descargas en paralelo con `--hilos 4`.

Solo usa datos públicos de mercado, no necesita API key.

## Tests

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium   # para las pruebas de la web
python -m pytest
```

Además de las del scanner en Python, `tests/test_web_browser.py` abre la web en Chromium con
Binance y GitHub simulados y comprueba el escaneo (peticiones que no responden, errores y
pausas de Binance), el guardado en GitHub tras escanear, las estrellas, las columnas del
seguimiento, «Rumbo al 50», el filtro de acumulación, el índice de giro (que da lo mismo que
`giro.py` con las mismas velas), el resumen del libro de órdenes y la vista en el móvil. El workflow
**Scanner** las pasa en cada cambio. Sin Playwright instalado se omiten.

> Esto es una herramienta de filtrado, no una recomendación de inversión.
