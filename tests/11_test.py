import configparser
import sys
import time
from datetime import datetime
from pathlib import Path

# Parámetros ajustables de la prueba (actividad legítima sobre 5 archivos en < 10s)
ARCHIVOS_OBJETIVO = [
    "notas_reunion01.txt",
    "notas_reunion02.txt",
    "notas_reunion03.txt",
    "notas_reunion04.txt",
    "notas_reunion05.txt",
]
PAUSA = 0.4  # 5 archivos con 0.4s entre ediciones = ~1.6s en total (< 10s)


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


def modificar_legitimamente(watch_dir: Path, nombres: list[str], pausa: float) -> tuple[list[str], str]:
    rutas = [watch_dir / nombre for nombre in nombres]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el archivo objetivo: {ruta}")

    marcas: list[str] = []
    marca_disparador = ""
    total = len(rutas)

    for idx, ruta in enumerate(rutas, start=1):
        ahora = datetime.now()
        marca = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        with ruta.open("a", encoding="utf-8") as fh:
            fh.write(f"[Actualización legítima de usuario] Revisión de minuta #{idx} | {marca}\n")

        linea = f"[{idx}/{total}] {ruta.name} | {marca}"
        marcas.append(linea)
        print(f"[P11] {linea}")

        if idx == total:
            marca_disparador = marca

        if idx < total and pausa > 0:
            time.sleep(pausa)

    return marcas, marca_disparador


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_11.txt"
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
        print(f"[P11] Iniciando prueba de falso positivo sobre {watch_dir} (umbral 5 / 10s)")
        marcas, marca_disparador = modificar_legitimamente(
            watch_dir,
            nombres=ARCHIVOS_OBJETIVO,
            pausa=PAUSA,
        )

        reporte = [
            "---------- PRUEBA 11 ----------",
            "Acción: Modificación legítima de 5 archivos comunes en menos de 10s (falso positivo)",
            f"Carpeta vigilada: {watch_dir}",
            *marcas,
            f"Marca temporal evento disparador (5.º archivo): {marca_disparador}",
        ]
        guardar_resultado(results_dir, reporte)
        print("[P11] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P11] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
