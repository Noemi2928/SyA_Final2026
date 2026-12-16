import configparser
import sys
from datetime import datetime
from pathlib import Path

ARCHIVO_OBJETIVO = "claves_acceso.txt"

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


def renombrar_archivo(origen: Path) -> Path:
    if not origen.is_file():
        raise FileNotFoundError(f"No se encontró el archivo objetivo: {origen}")

    destino = origen.with_name(f"{origen.stem}_renombrado{origen.suffix}")
    if destino.exists():
        raise FileExistsError(f"El archivo destino ya existe: {destino}")

    origen.rename(destino)
    return destino


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_01.txt"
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
        origen = watch_dir / ARCHIVO_OBJETIVO

        ahora = datetime.now()
        marca_log = ahora.strftime("%Y-%m-%d %H:%M:%S")
        marca_precisa = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        destino = renombrar_archivo(origen)

        reporte = [
            "---------- PRUEBA 01 ----------",
            "Acción: Cambio de nombre de un archivo común con configuración predeterminada (5 archivos / 10s)",
            f"Carpeta vigilada: {origen.parent}",
            f"Archivo origen: {origen}",
            f"Archivo destino: {destino}",
            f"Marca temporal (formato log): {marca_log}",
            f"Marca temporal precisa: {marca_precisa}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P01] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P01] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
