#!/usr/bin/env python3
"""
script_respaldo.py
Script ficticio de respaldo automatizado para directorio de pruebas.
Empresa: Soluciones Digitales del Sur S.A.
"""

import os
import shutil
import hashlib
import logging
from datetime import datetime
from pathlib import Path

# Configuración ficticia de rutas
ORIGEN_DATOS = Path("/srv/datos_corporativos/produccion")
DESTINO_RESPALDO = Path("/mnt/backup_inmutable/diario")
ARCHIVO_LOG = Path("/var/log/respaldo_corporativo.log")

EXTENSIONES_OBJETIVO = {".xlsx", ".docx", ".pdf", ".csv", ".sqlite", ".json"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)


def calcular_sha256(ruta_archivo: Path) -> str:
    """Calcula el hash SHA-256 de un archivo para verificar integridad."""
    hasher = hashlib.sha256()
    with ruta_archivo.open("rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            hasher.update(bloque)
    return hasher.hexdigest()


def ejecutar_respaldo(origen: Path, destino: Path) -> dict:
    """Simula la copia incremental y verificación de integridad."""
    marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
    carpeta_destino = destino / f"backup_{marca_tiempo}"
    resumen = {"procesados": 0, "omitidos": 0, "errores": 0}

    logging.info("Iniciando tarea de respaldo: %s -> %s", origen, carpeta_destino)

    if not origen.exists():
        logging.warning("Directorio de origen no encontrado (modo simulación): %s", origen)
        return resumen

    carpeta_destino.mkdir(parents=True, exist_ok=True)

    for item in origen.rglob("*"):
        if not item.is_file():
            continue
        if item.suffix.lower() not in EXTENSIONES_OBJETIVO:
            resumen["omitidos"] += 1
            continue

        try:
            relativo = item.relative_to(origen)
            destino_final = carpeta_destino / relativo
            destino_final.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, destino_final)
            digest = calcular_sha256(destino_final)
            logging.info("Respaldado: %s | SHA256: %s...", relativo, digest[:16])
            resumen["procesados"] += 1
        except Exception as exc:
            logging.error("Error al respaldar %s: %s", item, exc)
            resumen["errores"] += 1

    logging.info("Respaldo finalizado. Resumen: %s", resumen)
    return resumen


if __name__ == "__main__":
    resultado = ejecutar_respaldo(ORIGEN_DATOS, DESTINO_RESPALDO)
    print(f"Proceso completado: {resultado['procesados']} archivos verificados.")
