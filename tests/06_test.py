import configparser
import sys
import time
from datetime import datetime
from pathlib import Path

ARCHIVOS_OBJETIVO = [
    "notas_reunion01.txt",
    "notas_reunion02.txt",
    "notas_reunion03.txt",
]
SUBCARPETA_DESTINO = "subcarpeta_prueba06"
PAUSA = 1.2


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


def mover_archivos_a_subcarpeta(
    watch_dir: Path,
    nombres: list[str],
    subcarpeta: str,
    pausa: float,
) -> tuple[list[str], str]:
    rutas_origen = [watch_dir / nombre for nombre in nombres]
    for ruta in rutas_origen:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el archivo objetivo: {ruta}")

    carpeta_destino = watch_dir / subcarpeta
    carpeta_destino.mkdir(parents=True, exist_ok=True)

    marcas: list[str] = []
    marca_disparador = ""
    total = len(rutas_origen)

    for idx, origen in enumerate(rutas_origen, start=1):
        destino = carpeta_destino / origen.name
        if destino.exists():
            raise FileExistsError(f"El archivo destino ya existe: {destino}")

        ahora = datetime.now()
        marca = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        origen.rename(destino)

        linea = f"[{idx}/{total}] {origen.name} -> {destino.relative_to(watch_dir)} | {marca}"
        marcas.append(linea)
        print(f"[P06] {linea}")

        if idx == total:
            marca_disparador = marca

        if idx < total and pausa > 0:
            time.sleep(pausa)

    return marcas, marca_disparador


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_06.txt"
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
        print(f"[P06] Iniciando prueba sobre {watch_dir} (umbral 3 / 5s, objetivo ~4s)")
        marcas, marca_disparador = mover_archivos_a_subcarpeta(
            watch_dir,
            nombres=ARCHIVOS_OBJETIVO,
            subcarpeta=SUBCARPETA_DESTINO,
            pausa=PAUSA,
        )

        reporte = [
            "---------- PRUEBA 06 ----------",
            "Acción: Mover 3 archivos distintos a una subcarpeta en aprox. 4s (umbral 3 archivos / 5s)",
            f"Carpeta vigilada: {watch_dir}",
            *marcas,
            f"Marca temporal evento disparador (3.er archivo): {marca_disparador}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P06] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P06] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
