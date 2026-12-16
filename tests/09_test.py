import configparser
import sys
from datetime import datetime
from pathlib import Path

# Sufijo que se agregará al nombre del archivo señuelo
SUFIJO_RENOMBRADO = "_renombrado"


def localizar_config(script_dir: Path) -> Path | None:
    for candidato in [script_dir, *script_dir.parents]:
        posible = candidato / "config.ini"
        if posible.is_file():
            return posible.resolve()
    return None


def resolver_ruta_canary(config_path: Path | None, base_proyecto: Path) -> Path:
    raw_dir = "./files"
    canary_name = ".00_canary_file.txt"

    if config_path and config_path.is_file():
        config = configparser.ConfigParser()
        config.read(config_path, encoding="utf-8")
        raw_dir = config.get("RUTAS", "carpeta_vigilada", fallback="./files").strip()
        canary_name = config.get("RUTAS", "archivo_canary", fallback=".00_canary_file.txt").strip()

    candidata = Path(raw_dir)
    watch_dir = candidata.resolve() if candidata.is_absolute() else (base_proyecto / candidata).resolve()

    if not watch_dir.is_dir():
        raise FileNotFoundError(f"No existe la carpeta vigilada: {watch_dir}")

    canary_path = watch_dir / canary_name
    if not canary_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo señuelo: {canary_path}")

    return canary_path


def renombrar_canary(canary_path: Path, sufijo: str) -> tuple[Path, str, str]:
    destino = canary_path.with_name(f"{canary_path.name}{sufijo}")
    if destino.exists():
        raise FileExistsError(f"El archivo destino ya existe: {destino}")

    ahora = datetime.now()
    marca_log = ahora.strftime("%Y-%m-%d %H:%M:%S")
    marca_precisa = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

    canary_path.rename(destino)
    return destino, marca_log, marca_precisa


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_09.txt"
    with salida.open("w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return salida


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    config_path = localizar_config(script_dir)
    base_proyecto = config_path.parent if config_path else script_dir
    results_dir = base_proyecto / "tests/results"

    try:
        canary_path = resolver_ruta_canary(config_path, base_proyecto)
        destino, marca_log, marca_precisa = renombrar_canary(canary_path, SUFIJO_RENOMBRADO)

        reporte = [
            "---------- PRUEBA 09 ----------",
            "Acción: Cambiar el nombre del archivo señuelo (canary file)",
            f"Carpeta vigilada: {canary_path.parent}",
            f"Señuelo origen: {canary_path}",
            f"Señuelo destino: {destino}",
            f"Marca temporal (formato log): {marca_log}",
            f"Marca temporal precisa: {marca_precisa}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P09] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P09] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
