import configparser
import sys
import time
from datetime import datetime
from pathlib import Path

# Parámetros ajustables de la prueba
ARCHIVOS_OBJETIVO = [
    "notas_reunion01.txt",
    "notas_reunion02.txt",
    "notas_reunion03.txt",
    "notas_reunion04.txt",
    "notas_reunion05.txt",
]
EXTENSION_SIMULADA = ".locked"
PAUSA = 0.4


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


def cambiar_extension_archivos(
    watch_dir: Path,
    nombres: list[str],
    extension: str,
    pausa: float,
) -> tuple[list[str], str]:
    rutas = [watch_dir / nombre for nombre in nombres]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el archivo objetivo: {ruta}")

    marcas: list[str] = []
    marca_disparador = ""

    for idx, ruta in enumerate(rutas, start=1):
        destino = ruta.with_name(f"{ruta.name}{extension}")
        if destino.exists():
            raise FileExistsError(f"El archivo destino ya existe: {destino}")

        ahora = datetime.now()
        marca = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        ruta.rename(destino)

        marcas.append(f"Archivo {idx}: {ruta.name} -> {destino.name} | {marca}")
        if idx == len(rutas):
            marca_disparador = marca

        if idx < len(rutas) and pausa > 0:
            time.sleep(pausa)

    return marcas, marca_disparador


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_03.txt"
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
        marcas, marca_disparador = cambiar_extension_archivos(
            watch_dir,
            nombres=ARCHIVOS_OBJETIVO,
            extension=EXTENSION_SIMULADA,
            pausa=PAUSA,
        )

        reporte = [
            "---------- PRUEBA 03 ----------",
            f"Acción: Cambio de extensión ({EXTENSION_SIMULADA}) en 5 archivos distintos en menos de 10s (umbral 5 / 10s)",
            f"Carpeta vigilada: {watch_dir}",
            *marcas,
            f"Marca temporal evento disparador (5.º archivo): {marca_disparador}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P03] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P03] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
