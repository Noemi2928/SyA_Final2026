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
GAP = 10.5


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


def renombrar_con_prefijo(origen: Path, indice: int) -> Path:
    prefijo = f"{indice:02d}_"
    if origen.name.startswith(prefijo):
        raise ValueError(f"El archivo '{origen.name}' ya empieza con '{prefijo}'.")

    destino = origen.with_name(f"{prefijo}{origen.name}")
    if destino.exists():
        raise FileExistsError(f"El archivo destino ya existe: {destino}")

    origen.rename(destino)
    return destino


def guardar_resultado(results_dir: Path, lineas: list[str]) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    salida = results_dir / "prueba_04.txt"
    with salida.open("w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return salida


def main() -> None:
    if GAP <= 10.0:
        print("[AVISO P04] GAP es menor o igual a 10s; para superar la ventana de 10s conviene usar > 10s.")

    script_dir = Path(__file__).resolve().parent
    config_path = localizar_config(script_dir)
    base_proyecto = config_path.parent if config_path else script_dir
    results_dir = base_proyecto / "tests/results"

    try:
        watch_dir = resolver_carpeta_vigilada(config_path, base_proyecto)
        objetivos = [watch_dir / nombre for nombre in ARCHIVOS_OBJETIVO]
        for ruta in objetivos:
            if not ruta.is_file():
                raise FileNotFoundError(f"No se encontró el archivo objetivo: {ruta}")

        reporte = [
            "----- PRUEBA 04 -----",
            "Acción: Renombrar 5 archivos distintos con pausas > 10s entre cada uno (umbral 5 / 10s)",
            f"Carpeta vigilada: {watch_dir}",
            f"Intervalo configurado entre acciones: {GAP:.2f}s",
            "--- Secuencia de eventos ---",
        ]

        total = len(objetivos)
        t_previo = None

        for idx, origen in enumerate(objetivos, start=1):
            if idx > 1 and GAP > 0:
                print(f"[P04] Esperando {GAP}s antes del siguiente cambio...")
                time.sleep(GAP)

            ahora = datetime.now()
            marca_log = ahora.strftime("%Y-%m-%d %H:%M:%S")
            marca_precisa = ahora.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            t_actual = time.monotonic()

            delta_str = f"{t_actual - t_previo:.3f}s" if t_previo is not None else "inicio"
            destino = renombrar_con_prefijo(origen, idx)

            bloque = (
                f"[{idx}/{total}] {origen.name} -> {destino.name}\n"
                f"          Marca temporal: {marca_log}\n"
                f"          Marca temporal precisa: {marca_precisa}\n"
                f"          Tiempo desde el anterior: {delta_str}"
            )
            reporte.append(bloque)
            print(f"[P04] {bloque}")
            t_previo = t_actual

        guardar_resultado(results_dir, reporte)
        print("[P04] Ejecución terminada.")
    except Exception as exc:
        print(f"[ERROR P04] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
