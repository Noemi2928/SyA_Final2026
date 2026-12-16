import configparser
import sys
import time
from datetime import datetime
from pathlib import Path

# Parámetros ajustables de la prueba (umbral 3 archivos / 5s -> cambios en segundos 0, 3 y 7)
ARCHIVOS_OBJETIVO = [
    "notas_reunion01.txt",
    "notas_reunion02.txt",
    "notas_reunion03.txt",
]
EXTENSION_SIMULADA = ".locked"
SEGUNDOS_OBJETIVO = [0.0, 3.0, 7.0]


def localizar_config(script_dir: Path) -> Path | None:
    for candidato in [script_dir, *script_dir.parents]:
        posible = candidato / "config.ini"
        if posible.is_file():
            return posible.resolve()
    return None


def resolver_carpeta_vigilada(config_path: Path | None, base_proyecto: Path) -> Path:
    raw_dir = "./files"
    if config_path and config_path.is_file():
        config = configparser.ConfigParser()
        config.read(config_path, encoding="utf-8")
        raw_dir = config.get("RUTAS", "carpeta_vigilada", fallback="./files").strip()

    candidata = Path(raw_dir)
    watch_dir = candidata.resolve() if candidata.is_absolute() else (base_proyecto / candidata).resolve()

    if not watch_dir.is_dir():
        raise FileNotFoundError(f"No existe la carpeta vigilada: {watch_dir}")
    return watch_dir


def cambiar_extension_en_tiempos(
    watch_dir: Path,
    nombres: list[str],
    extension: str,
    segundos_objetivo: list[float],
) -> list[str]:
    if len(nombres) != len(segundos_objetivo):
        raise ValueError("ARCHIVOS_OBJETIVO y SEGUNDOS_OBJETIVO deben tener la misma cantidad de elementos.")

    rutas = [watch_dir / nombre for nombre in nombres]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el archivo objetivo: {ruta}")

    lineas: list[str] = []
    total = len(rutas)
    t_inicio = time.monotonic()

    for idx, (origen, segundo_obj) in enumerate(zip(rutas, segundos_objetivo), start=1):
        restante = segundo_obj - (time.monotonic() - t_inicio)
        if restante > 0:
            print(f"[P07] Esperando {restante:.2f}s para el cambio en ~{segundo_obj:.1f}s...")
            time.sleep(restante)

        destino = origen.with_name(f"{origen.name}{extension}")
        if destino.exists():
            raise FileExistsError(f"El archivo destino ya existe: {destino}")

        ahora = datetime.now()
        marca = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        t_real = time.monotonic() - t_inicio

        origen.rename(destino)

        bloque = (
            f"[{idx}/{total}] {origen.name} -> {destino.name}\n"
            f"          Segundo relativo: {t_real:.3f}s (objetivo: {segundo_obj:.1f}s)\n"
            f"          Marca temporal: {marca}"
        )
        lineas.append(bloque)
        print(f"[P07] {bloque}")

    return lineas


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_07.txt"
    with salida.open("w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return salida


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    config_path = localizar_config(script_dir)
    base_proyecto = config_path.parent if config_path else script_dir
    results_dir = base_proyecto / "tests/results"

    try:
        watch_dir = resolver_carpeta_vigilada(config_path, base_proyecto)
        print(f"[P07] Iniciando prueba sobre {watch_dir} (umbral 3 / 5s, segundos {SEGUNDOS_OBJETIVO})")
        detalles = cambiar_extension_en_tiempos(
            watch_dir,
            nombres=ARCHIVOS_OBJETIVO,
            extension=EXTENSION_SIMULADA,
            segundos_objetivo=SEGUNDOS_OBJETIVO,
        )

        reporte = [
            "---------- PRUEBA 07 ----------",
            f"Acción: Cambiar extensión ({EXTENSION_SIMULADA}) de 3 archivos distintos en segundos {SEGUNDOS_OBJETIVO} (umbral 3 / 5s)",
            f"Carpeta vigilada: {watch_dir}",
            *detalles,
        ]
        guardar_resultado(results_dir, reporte)
        print("[P07] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P07] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
