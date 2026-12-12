import os
import time
import hashlib
import configparser
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Valores por defecto para el programa
DEFAULTS = {
    "RUTAS": {
        "carpeta_vigilada": "./files",
        "archivo_log": "/var/log/archivo_log.txt",
    },
    "DETECCION": {
        "umbral_archivos": 5,
        "ventana_segundos": 10,
    },
}

class MyHandler(FileSystemEventHandler):

    def __init__(self, archivo_config="config.ini"):
        config = configparser.ConfigParser()
        config.read(archivo_config, encoding="utf-8")

        self.watchDirectory = os.path.normpath(self.leer_valor(config, "RUTAS", "carpeta_vigilada", str))
        ruta_log = os.path.normpath(self.leer_valor(config, "RUTAS", "archivo_log", str))
        self.umbral_archivos = self.leer_valor(config, "DETECCION", "umbral_archivos", int, minimo=1)
        self.ventana_segundos = self.leer_valor(config, "DETECCION", "ventana_segundos", int, minimo=1)

        # Verificar que exista la carpeta a monitorear
        if not os.path.isdir(self.watchDirectory):
            raise FileNotFoundError(f"ERROR. La carpeta '{self.watchDirectory}' que desea monitorear no existe.")

        # Verificar que el log no termine dentro de la misma carpeta a monitorear
        dir_monitor_abs = os.path.abspath(self.watchDirectory)
        ruta_log_abs = os.path.abspath(ruta_log)

        is_intern = (os.path.commonpath([dir_monitor_abs, ruta_log_abs]) == dir_monitor_abs)

        if is_intern:
            raise ValueError(
                f"ERROR. El archivo de log '{ruta_log}' no puede estar dentro"
                f" de la carpeta monitoreada '{self.watchDirectory}'.")

        # Crear la carpeta del log y archivo si no existen
        carpeta_log = os.path.dirname(ruta_log)
        if carpeta_log:
            os.makedirs(carpeta_log, exist_ok=True)
        if not os.path.exists(ruta_log):
            with open(ruta_log, "a"):
                pass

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
    
    def leer_valor(self, config, seccion, clave, tipo=str, minimo=None):
        default_val = DEFAULTS[seccion][clave]

        raw = config.get(seccion, clave, fallback="").strip()
        if not raw:
            return default_val

        try:
            valor = tipo(raw)
        except ValueError:
            return default_val

        if minimo is not None and valor < minimo:
            return default_val

        return valor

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
                logging.info(f"[MODIFICADO] {ruta} | Hash previo: {hash_anterior} -> Hash nuevo: {nuevo_hash}")
            else:
                # El evento se disparó, pero el contenido binario es idéntico
                logging.info(f"[SIN CAMBIOS DE CONTENIDO] {ruta}")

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

            same_dir = os.path.dirname(ruta) == os.path.dirname(ruta_destino)
            ext_origen = os.path.splitext(ruta)[1]
            ext_destino = os.path.splitext(ruta_destino)[1]

            if same_dir and ext_origen != ext_destino:
                accion = "CAMBIO DE EXTENSIÓN"
            elif same_dir:
                accion = "RENOMBRADO"
            else:
                accion = "MOVIDO"

            logging.info(f"[{accion}] {ruta} -> {ruta_destino} | SHA-256: {hash_movido}")

try:
    handler = MyHandler()
except (FileNotFoundError, ValueError) as exc:
    print(exc)
    raise SystemExit(1)

observer = Observer()
observer.schedule(handler, path=handler.watchDirectory, recursive=True)
observer.start()

logging.info(f"Iniciando monitoreo en: {handler.watchDirectory}")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    logging.info("Monitoreo detenido por el usuario.\n")
    observer.stop()
observer.join()
