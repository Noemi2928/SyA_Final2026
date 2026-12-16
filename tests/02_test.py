import configparser
import sys
import time
from datetime import datetime
from pathlib import Path

# Parámetros ajustables de la prueba
VECES = 5
PAUSA = 0.3
ARCHIVO_OBJETIVO = "notas_reunion02.txt"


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


def modificar_mismo_archivo(objetivo: Path, veces: int, pausa: float) -> list[str]:
    if not objetivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo objetivo: {objetivo}")

    cantidad = max(5, veces)
    marcas: list[str] = []

    for i in range(1, cantidad + 1):
        ahora = datetime.now()
        marca = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        with objetivo.open("a", encoding="utf-8") as fh:
            fh.write(f"[Caso 02 - Iteración {i}] Actualización de prueba: {marca}\n")
        marcas.append(f"Iteración {i}: {marca}")
        if i < cantidad and pausa > 0:
            time.sleep(pausa)

    return marcas


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_02.txt"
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
        objetivo = watch_dir / ARCHIVO_OBJETIVO
        cantidad_real = max(5, VECES)
        marcas = modificar_mismo_archivo(objetivo, veces=VECES, pausa=PAUSA)

        reporte = [
            "---------- PRUEBA 02 ----------",
            f"Acción: {cantidad_real} modificaciones sobre el mismo archivo en menos de 10s (umbral 5 / 10s)",
            f"Archivo objetivo: {objetivo}",
            *marcas,
        ]
        guardar_resultado(results_dir, reporte)
        print("[P02] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P02] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
