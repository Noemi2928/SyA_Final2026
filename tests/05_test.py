import configparser
import sys
from datetime import datetime
from pathlib import Path

# Parámetros ajustables de la prueba
ARCHIVO_OBJETIVO = "notas_reunion01.txt"
SUBCARPETA_DESTINO = "subcarpeta_prueba05"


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


def mover_a_subcarpeta(watch_dir: Path, nombre_archivo: str, subcarpeta: str) -> tuple[Path, Path]:
    origen = watch_dir / nombre_archivo
    if not origen.is_file():
        raise FileNotFoundError(f"No se encontró el archivo objetivo: {origen}")

    carpeta_destino = watch_dir / subcarpeta
    carpeta_destino.mkdir(parents=True, exist_ok=True)

    destino = carpeta_destino / origen.name
    if destino.exists():
        raise FileExistsError(f"El archivo destino ya existe: {destino}")

    origen.rename(destino)
    return origen, destino


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_05.txt"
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

        ahora = datetime.now()
        marca_log = ahora.strftime("%Y-%m-%d %H:%M:%S")
        marca_precisa = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        origen, destino = mover_a_subcarpeta(watch_dir, ARCHIVO_OBJETIVO, SUBCARPETA_DESTINO)

        reporte = [
            "---------- PRUEBA 05 ----------",
            "Acción: Mover un archivo común a una subcarpeta con umbral configurado en 1 archivo",
            f"Carpeta vigilada: {watch_dir}",
            f"Archivo origen: {origen}",
            f"Archivo destino: {destino}",
            f"Marca temporal (formato log): {marca_log}",
            f"Marca temporal precisa: {marca_precisa}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P05] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P05] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
