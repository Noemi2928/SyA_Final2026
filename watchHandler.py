import os
import time
import hashlib
import configparser
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class MyHandler(FileSystemEventHandler):

    def __init__(self, archivo_config="config.ini"):
        config = configparser.ConfigParser()
        config.read(archivo_config, encoding="utf-8")
        
        self.watchDirectory = config["RUTAS"]["carpeta_vigilada"]
        ruta_log = config["RUTAS"]["archivo_log"]

        # Configuración del log
        logging.basicConfig(
            filename=ruta_log,
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            encoding="utf-8"
        )

        # Diccionario en memoria para guardar { "ruta_normalizada": "hash_sha256" }
        self.hashes = {}
        self.inicializar_hashes()

    def calcular_hash(self, ruta_archivo):
        """Calcula el hash SHA-256 leyendo el archivo en bloques para no saturar la RAM."""
        sha256 = hashlib.sha256()
        try:
            with open(ruta_archivo, "rb") as f:
                for bloque in iter(lambda: f.read(4096), b""):
                    sha256.update(bloque)
            return sha256.hexdigest()
        except (PermissionError, FileNotFoundError, IsADirectoryError):
            # Ocurre si el archivo aún se está escribiendo o fue borrado muy rápido
            return None

    def inicializar_hashes(self):
        """Recorre todo el directorio al inicio y registra los hashes iniciales."""
        logging.info(f"Calculando hashes iniciales en: {self.watchDirectory}")
        
        for raiz, _, archivos in os.walk(self.watchDirectory):
            for nombre in archivos:
                ruta_completa = os.path.normpath(os.path.join(raiz, nombre))
                hash_actual = self.calcular_hash(ruta_completa)
                if hash_actual:
                    self.hashes[ruta_completa] = hash_actual
                    logging.info(f"[INICIAL] {ruta_completa} | SHA-256: {hash_actual}")

    def on_any_event(self, event):
        # Ignorar eventos de carpetas
        if event.is_directory:
            return

        # Normalizar ruta evita problemas entre '/' y '\' en Windows/Linux
        ruta = os.path.normpath(event.src_path)

        if event.event_type == "created":
            nuevo_hash = self.calcular_hash(ruta)
            if nuevo_hash:
                self.hashes[ruta] = nuevo_hash
                logging.info(f"[CREADO] {ruta} | SHA-256: {nuevo_hash}")

        elif event.event_type == "modified":
            nuevo_hash = self.calcular_hash(ruta)
            if not nuevo_hash:
                return

            hash_anterior = self.hashes.get(ruta)

            if hash_anterior is None:
                # Si no estaba registrado antes, se guarda
                self.hashes[ruta] = nuevo_hash
                logging.info(f"[MODIFICADO - NUEVO REGISTRO] {ruta} | SHA-256: {nuevo_hash}")
            elif nuevo_hash != hash_anterior:
                # El contenido realmente cambió
                self.hashes[ruta] = nuevo_hash
                logging.info(f"[MODIFICADO] {ruta} | Hash anterior: {hash_anterior} -> Hash nuevo: {nuevo_hash}")
            else:
                # El evento se disparó, pero el contenido binario es idéntico
                logging.debug(f"[SIN CAMBIOS DE CONTENIDO] {ruta}")

        elif event.event_type == "deleted":
            hash_eliminado = self.hashes.pop(ruta, "Desconocido")
            logging.info(f"[ELIMINADO] {ruta} | Último SHA-256: {hash_eliminado}")

        elif event.event_type == "moved":
            ruta_destino = os.path.normpath(event.dest_path)
            # Transferimos el hash de la ruta vieja a la nueva sin tener que recalcularlo
            hash_movido = self.hashes.pop(ruta, None)
            if not hash_movido:
                hash_movido = self.calcular_hash(ruta_destino)
            
            if hash_movido:
                self.hashes[ruta_destino] = hash_movido
            logging.info(f"[MOVIDO] {ruta} -> {ruta_destino} | SHA-256: {hash_movido}")

handler = MyHandler()
observer = Observer()
observer.schedule(handler, path=handler.watchDirectory, recursive=True)
observer.start()

logging.info(f"Iniciando monitoreo en: {handler.watchDirectory}")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    logging.info("Monitoreo detenido por el usuario.")
    observer.stop()
observer.join()
