"""Línea de comandos: ``python -m momento_a``."""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from .binance import FUTURES, FUTURES_URL, SPOT, SPOT_URL, BinanceClient, BinanceError
from .report import build_payload, chart_intervals, fetch_chart_candles, write_report
from .scanner import INTERVALS, SORT_KEYS, Criteria, ScanResult, Signal, one_per_coin, scan
from .seguimiento import record_scan

MARKET_CHOICES = {"spot": (SPOT,), "futuros": (FUTURES,), "ambos": (SPOT, FUTURES)}
MARKET_LABELS = {SPOT: "SPOT", FUTURES: "FUT"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m momento_a",
        description=(
            "Scanner de Binance (spot y futuros), en velas de 1D por defecto. Muestra las "
            "criptomonedas en tendencia bajista (MA7 < MA25 < MA99) cuya vela está muy cerca o "
            "por encima de la MA(7) mientras la MA(7) sigue debajo de la MA(25)."
        ),
    )
    p.add_argument("--mercado", choices=MARKET_CHOICES, default="ambos",
                   help="mercados a escanear (por defecto: ambos)")
    p.add_argument("--intervalo", choices=INTERVALS, default="1d",
                   help="temporalidad de las velas (por defecto: 1d)")
    p.add_argument("--cotizacion", default="USDT", metavar="MONEDA",
                   help="moneda de cotización de los pares (por defecto: USDT)")
    p.add_argument("--tolerancia", type=float, default=2.0, metavar="PCT",
                   help="%% máximo por debajo de la MA(7) para contar como 'muy cerca' (por defecto: 2)")
    p.add_argument("--max-encima", type=float, default=None, metavar="PCT",
                   help="descarta velas más de PCT %% por encima de la MA(7) (por defecto: sin límite)")
    p.add_argument("--sin-ma99", action="store_true",
                   help="no exigir MA25 < MA99 (basta con MA7 < MA25)")
    p.add_argument("--permitir-roja", action="store_true",
                   help="incluir también velas rojas (por defecto solo verdes)")
    p.add_argument("--vela-cerrada", action="store_true",
                   help="evaluar la última vela cerrada en vez de la vela en curso")
    p.add_argument("--acumulacion", type=float, default=None, metavar="PCT",
                   help="exigir acumulación: velas seguidas antes de la evaluada con variación dentro de ±PCT %%")
    p.add_argument("--acum-dias", type=int, default=5, metavar="N",
                   help="velas de acumulación necesarias con --acumulacion (por defecto: 5)")
    p.add_argument("--volumen-min", type=float, default=0.0, metavar="N",
                   help="volumen mínimo en las últimas 24 h, en la moneda de cotización")
    p.add_argument("--orden", choices=SORT_KEYS, default="fuerza",
                   help="fuerza: vela más fuerte · rango: vela con más recorrido, de mínimo a máximo · ma7: más pegadas a la MA7 · cruce: MA7 más "
                        "cerca de la MA25 · bajista: más lejos de la MA99 · volumen y variacion: "
                        "de las últimas 24 h · simbolo")
    p.add_argument("--top", type=int, default=0, metavar="N", help="mostrar solo los N primeros")
    p.add_argument("--csv", metavar="FICHERO", help="guardar los resultados en CSV")
    p.add_argument("--json", metavar="FICHERO",
                   help="guardar los resultados en JSON, con las velas (se abre en la web con «Cargar informe»)")
    p.add_argument("--markdown", metavar="FICHERO",
                   help="guardar un informe en Markdown (lo usa el resumen de GitHub Actions)")
    p.add_argument("--html", metavar="FICHERO",
                   help="crear el informe con los gráficos interactivos de los pares encontrados")
    p.add_argument("--escaneo-diario", metavar="ARCHIVO",
                   help="filtros del escaneo diario (escaneo-diario.json): los «principal» y, si dan menos de "
                        "«minimo_monedas» monedas, los de «respaldo»; sustituyen a las demás opciones de filtro")
    p.add_argument("--seguimiento", metavar="CARPETA",
                   help="guardar las monedas encontradas en el seguimiento de CARPETA (AAAA-MM-DD.json), "
                        "con su índice de giro y su libro de órdenes, como la web al escanear")
    p.add_argument("--hilos", type=int, default=8, help="descargas en paralelo (por defecto: 8)")
    p.add_argument("--spot-url", default=SPOT_URL, help=f"URL base de spot (por defecto: {SPOT_URL})")
    p.add_argument("--futuros-url", default=FUTURES_URL,
                   help=f"URL base de futuros (por defecto: {FUTURES_URL})")
    return p


def fmt_price(value: float) -> str:
    if value >= 1000:
        return f"{value:,.2f}"
    if value >= 1:
        return f"{value:.4f}"
    if value <= 0:
        return f"{value:g}"
    decimals = min(-math.floor(math.log10(value)) + 3, 12)  # 4 cifras significativas
    return f"{value:.{decimals}f}"


def fmt_volume(value: Optional[float]) -> str:
    if value is None:
        return "-"
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= limit:
            return f"{value / limit:.1f}{suffix}"
    return f"{value:.0f}"


def fmt_time(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def tf_label(interval: str) -> str:
    """1d -> 1D, 1w -> 1W, como en los gráficos de Binance."""
    return interval.upper() if interval[-1] in "dw" else interval


def describe(criteria: Criteria) -> str:
    parts = ["MA7 < MA25 < MA99" if criteria.require_ma99 else "MA7 < MA25"]
    near = f"precio ≥ MA7 −{criteria.tolerance_pct:g}%"
    if criteria.max_above_pct is not None:
        near += f" y ≤ MA7 +{criteria.max_above_pct:g}%"
    parts.append(near)
    if criteria.require_green:
        parts.append("vela verde")
    if criteria.min_quote_volume:
        parts.append(f"volumen 24h ≥ {fmt_volume(criteria.min_quote_volume)}")
    if criteria.accumulation_pct is not None:
        parts.append(f"acumulación ±{criteria.accumulation_pct:g}% ≥ {criteria.accumulation_candles} velas")
    return " · ".join(parts)


def table_headers(quote: str) -> list[str]:
    return ["MERCADO", "PAR", "PRECIO", "VELA %", "RANGO %", "vs MA7 %", "MA7/MA25 %",
            "vs MA99 %", "VELAS≥MA7", f"VOL 24H ({quote})"]


def table_row(s: Signal) -> list[str]:
    return [
        MARKET_LABELS[s.instrument.market],
        s.instrument.symbol,
        fmt_price(s.price),
        f"{s.change_pct:+.2f}",
        f"{s.range_pct:.2f}",
        f"{s.dist_ma7_pct:+.2f}",
        f"{s.gap_ma7_ma25_pct:+.2f}",
        f"{s.dist_ma99_pct:+.2f}",
        str(s.bars_above_ma7),
        fmt_volume(s.quote_volume_24h),
    ]


def render_table(signals: Sequence[Signal], quote: str) -> str:
    headers = table_headers(quote)
    rows = [table_row(s) for s in signals]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    # Las dos primeras columnas son texto (izquierda); el resto, números (derecha).
    def line(cells: Sequence[str]) -> str:
        return "  ".join(c.ljust(w) if i < 2 else c.rjust(w) for i, (c, w) in enumerate(zip(cells, widths)))
    return "\n".join([line(headers), line(["-" * w for w in widths]), *(line(r) for r in rows)])


def render_markdown(signals: Sequence[Signal], quote: str, summary: Sequence[str], interval: str = "1d") -> str:
    """Informe en Markdown (para el resumen de GitHub Actions); cada par enlaza a Binance."""
    lines = [f"## Momento-A · scanner MA {tf_label(interval)}", "", *(f"- {line}" for line in summary), ""]
    if not signals:
        lines.append("Ningún par cumple los criterios ahora mismo.")
        return "\n".join(lines) + "\n"
    headers = table_headers(quote)
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|" + "|".join([":--", ":--"] + ["--:"] * (len(headers) - 2)) + "|")
    for s in signals:
        row = table_row(s)
        row[1] = f"[{row[1]}]({s.instrument.url})"
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


RECORD_FIELDS = (
    "mercado", "par", "base", "cotizacion", "apertura_vela_utc", "precio", "vela_pct", "rango_pct", "ma7", "ma25",
    "ma99", "vs_ma7_pct", "ma7_vs_ma25_pct", "vs_ma99_pct", "velas_sobre_ma7", "var_24h_pct",
    "volumen_24h", "url",
)


def signal_record(s: Signal) -> dict:
    return {
        "mercado": MARKET_LABELS[s.instrument.market],
        "par": s.instrument.symbol,
        "base": s.instrument.base,
        "cotizacion": s.instrument.quote,
        "apertura_vela_utc": fmt_time(s.candle_open_time),
        "precio": s.price,
        "vela_pct": round(s.change_pct, 4),
        "rango_pct": round(s.range_pct, 4),
        "ma7": s.ma7,
        "ma25": s.ma25,
        "ma99": s.ma99,
        "vs_ma7_pct": round(s.dist_ma7_pct, 4),
        "ma7_vs_ma25_pct": round(s.gap_ma7_ma25_pct, 4),
        "vs_ma99_pct": round(s.dist_ma99_pct, 4),
        "velas_sobre_ma7": s.bars_above_ma7,
        "var_24h_pct": s.change_24h_pct,
        "volumen_24h": s.quote_volume_24h,
        "url": s.instrument.url,
    }


def write_csv(path: str, signals: Sequence[Signal]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RECORD_FIELDS)
        writer.writeheader()
        writer.writerows(signal_record(s) for s in signals)


def write_json(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))


def progress_printer(what: str):
    def report(done: int, total: int) -> None:
        sys.stderr.write(f"\r{what}: {done}/{total}")
        if done == total:
            sys.stderr.write("\n")
        sys.stderr.flush()
    return report


CONFIG_MARKETS = {"ambos": "ambos", "spot": "spot", "futuros": "futuros", "futures": "futuros"}


def apply_config(args: argparse.Namespace, conf: dict) -> None:
    """Pone en ``args`` un juego de filtros del escaneo diario (mismos nombres que los filtros de la web)."""
    if not isinstance(conf, dict):
        raise ValueError("los filtros tienen que ser un objeto")
    number = lambda v: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None
    market = CONFIG_MARKETS.get(conf.get("mercado", "ambos"))
    interval = conf.get("intervalo", "1d")
    tolerance = number(conf.get("tolerancia"))
    if market is None or interval not in INTERVALS or tolerance is None:
        raise ValueError("faltan o no valen el mercado, las velas o el margen bajo la MA7")
    args.mercado, args.intervalo, args.tolerancia = market, interval, tolerance
    args.max_encima = number(conf.get("max_encima"))
    args.volumen_min = number(conf.get("min_volumen")) or 0.0
    args.sin_ma99 = not conf.get("ma99", True)
    args.permitir_roja = not conf.get("verde", True)
    args.vela_cerrada = bool(conf.get("cerrada", False))
    pct, days = number(conf.get("acum_pct")), number(conf.get("acum_dias"))
    args.acumulacion = pct if conf.get("acumulacion") and pct is not None else None
    args.acum_dias = int(days) if days else 5


def load_daily_config(path: str) -> tuple[dict, Optional[dict], int, str, int]:
    """Filtros del escaneo diario: (principal, respaldo o None, mínimo de monedas para no usar el respaldo, orden,
    máximo de monedas distintas que se guardan; 0 = sin máximo)."""
    conf = json.loads(Path(path).read_text(encoding="utf-8"))
    minimum = conf.get("minimo_monedas", 0)
    if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum < 0:
        raise ValueError("minimo_monedas tiene que ser un número entero")
    maximum = conf.get("maximo_monedas", 0)
    if not isinstance(maximum, int) or isinstance(maximum, bool) or maximum < 0:
        raise ValueError("maximo_monedas tiene que ser un número entero")
    order = conf.get("orden", "fuerza")
    if order not in SORT_KEYS:
        raise ValueError(f"orden tiene que ser uno de: {', '.join(SORT_KEYS)}")
    return conf["principal"], conf.get("respaldo"), minimum, order, maximum


def criteria_from_args(args: argparse.Namespace) -> Criteria:
    return Criteria(
        interval=args.intervalo,
        tolerance_pct=args.tolerancia,
        max_above_pct=args.max_encima,
        require_ma99=not args.sin_ma99,
        require_green=not args.permitir_roja,
        min_quote_volume=args.volumen_min,
        closed_candle=args.vela_cerrada,
        accumulation_pct=args.acumulacion,
        accumulation_candles=max(1, args.acum_dias),
    )


def main(argv: Optional[Sequence[str]] = None, client: Optional[BinanceClient] = None) -> int:
    args = build_parser().parse_args(argv)
    backup, minimum, maximum, origin = None, 0, 0, ""
    if args.escaneo_diario:
        try:
            main_conf, backup, minimum, args.orden, maximum = load_daily_config(args.escaneo_diario)
            apply_config(args, main_conf)
        except (OSError, ValueError, KeyError, AttributeError) as exc:
            print(f"Error: no se pueden leer los filtros del escaneo diario ({args.escaneo_diario}: {exc})", file=sys.stderr)
            return 1
        origin = "filtros principales"
    client = client or BinanceClient(spot_url=args.spot_url, futures_url=args.futuros_url)
    quote = args.cotizacion.upper()

    def run_scan() -> ScanResult:
        return scan(
            client,
            MARKET_CHOICES[args.mercado],
            quote,
            criteria_from_args(args),
            workers=max(1, args.hilos),
            on_progress=progress_printer(f"Descargando velas {tf_label(args.intervalo)}") if sys.stderr.isatty() else None,
        )

    try:
        result: ScanResult = run_scan()
        # Si los filtros principales del escaneo diario dan pocas monedas, se escanea con los de respaldo.
        if backup is not None and len(result.signals) < minimum:
            first = len(result.signals)
            try:
                apply_config(args, backup)
            except ValueError as exc:
                print(f"Error: los filtros de respaldo no valen ({exc})", file=sys.stderr)
                return 1
            result = run_scan()
            origin = f"filtros de respaldo (los principales dieron {first} {'moneda' if first == 1 else 'monedas'}, menos de {minimum})"
    except BinanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    criteria = criteria_from_args(args)

    signals = sorted(result.signals, key=SORT_KEYS[args.orden])
    matches = f"Coincidencias: {len(signals)}"
    if maximum:  # escaneo diario: cada moneda una vez y solo las primeras
        coins = one_per_coin(signals)
        signals = coins[:maximum]
        matches += f" ({len(coins)} monedas distintas; se guardan {len(signals)}, máximo {maximum}, por {args.orden})"
    shown = signals[: args.top] if args.top > 0 else signals

    per_market = ", ".join(
        f"{MARKET_LABELS[m]} {sum(i.market == m for i in result.instruments)}"
        for m in MARKET_CHOICES[args.mercado]
    )
    candle = "última vela cerrada" if criteria.closed_candle else "vela en curso"
    started = datetime.now(timezone.utc)
    summary = [
        f"Velas {tf_label(args.intervalo)} · {candle} · {started:%Y-%m-%d %H:%M} UTC · "
        f"{len(result.instruments)} pares ({per_market})",
        f"Criterios: {describe(criteria)}" + (f" · {origin}" if origin else ""),
        matches,
    ]
    for market, blocked in getattr(client, "fallbacks_used", {}).items():
        summary.append(
            f"{blocked} no está disponible desde esta ubicación (HTTP 451); "
            f"datos de {MARKET_LABELS[market]} tomados de {client.base_urls[market]}"
        )
    print("\n".join(summary) + "\n")
    if shown:
        print(render_table(shown, quote))
    else:
        print("Ningún par cumple los criterios ahora mismo.")

    for warning in result.warnings:
        print(f"\nAviso: {warning}", file=sys.stderr)
    if result.errors:
        print(f"\nAviso: {len(result.errors)} pares no se pudieron analizar:", file=sys.stderr)
        for name, msg in list(result.errors.items())[:5]:
            print(f"  {name}: {msg}", file=sys.stderr)

    if args.seguimiento:
        try:
            fecha, added, total = record_scan(client, signals, Path(args.seguimiento), args.intervalo,
                                              int(datetime.now(timezone.utc).timestamp() * 1000), workers=max(1, args.hilos))
        except BinanceError as exc:
            print(f"Error al guardar en el seguimiento: {exc}", file=sys.stderr)
            return 1
        print(f"\nSeguimiento {fecha}: {added} monedas nuevas ({total} en el día) en {args.seguimiento}")
    if args.csv:
        write_csv(args.csv, signals)
        print(f"\nCSV guardado en {args.csv}")
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as f:
            f.write(render_markdown(shown, quote, summary, args.intervalo))
    if args.json or args.html:
        # El informe lleva las velas de cada moneda en varias temporalidades, para sus gráficos.
        try:
            charts, chart_errors = fetch_chart_candles(
                client, [s.instrument for s in shown], chart_intervals(args.intervalo),
                workers=max(1, args.hilos),
            )
        except BinanceError as exc:
            print(f"Error al descargar las velas de los gráficos: {exc}", file=sys.stderr)
            return 1
        for name, msg in list(chart_errors.items())[:5]:
            print(f"Aviso: sin velas de {name}: {msg}", file=sys.stderr)
        payload = build_payload(replace(result, signals=shown), criteria, started, args.orden, charts, quote)
        if args.json:
            write_json(args.json, payload)
            print(f"JSON guardado en {args.json}")
        if args.html:
            write_report(args.html, payload)
            print(f"Informe con gráficos guardado en {args.html}")
    return 0
