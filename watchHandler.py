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
        "archivo_canary": ".00_canary_file.txt", # Usar '.' delante para ocultarlo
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
        canary_file = self.leer_valor(config, "RUTAS", "archivo_canary", str)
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
        self.canary_path = self.validar_canary(canary_file)
        self.inicializar_hashes()

        self.ventana_eventos = []
    
    def leer_valor(self, config, seccion, clave, tipo, minimo=None):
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

    def validar_canary(self, nombre_canary):
       nombre_canary = nombre_canary.strip()
       if (
            not nombre_canary
            or nombre_canary in (".", "..")
            or os.path.sep in nombre_canary
            or (os.path.altsep and os.path.altsep in nombre_canary)
        ):
            raise ValueError(
                f"ERROR. El archivo canario '{nombre_canary}' debe ser solo un nombre de archivo "
                f"(sin rutas ni separadores de carpeta) dentro de '{self.watchDirectory}'."
            )

       ruta_canary = os.path.normpath(os.path.join(self.watchDirectory, nombre_canary))

       if not os.path.exists(ruta_canary):
           with open(ruta_canary, "w") as f:
               f.write("Archivo señuelo de monitoreo. No modificar ni eliminar.\n")

       return ruta_canary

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

    def es_temporal(self, ruta):
        if not ruta:
            return False
        nombre = os.path.basename(ruta)
        sufijos = ("~", ".swp", ".swo", ".tmp", ".bak")
        return nombre.endswith(sufijos) or nombre.startswith(".goutputstream-")

    def on_any_event(self, event):
        # Ignorar eventos de carpetas
        if event.is_directory:
            return

        # Normalizar ruta evita problemas entre '/' y '\' en Windows/Linux
        ruta_origen = os.path.normpath(event.src_path)
        ruta_destino = (
            os.path.normpath(event.dest_path)
            if getattr(event, "dest_path", None)
            else None
        )

        is_canary = (ruta_origen == self.canary_path) or (ruta_destino == self.canary_path)
        umbral_alcanzado = False
        hash_previo = None
        nuevo_hash = None
        alterado = False
        riesgo = "BAJO"
        motivo = "Evento en archivo común dentro de los parámetros normales"
        accion = ""

        if is_canary and event.event_type in ("modified", "deleted", "moved"):
            riesgo = "ALTO"
            motivo = {
                "modified": "Modificación del archivo señuelo.",
                "deleted": "Eliminación del archivo señuelo.",
                "moved": "Cambio de nombre, extensión o movimiento del archivo señuelo.",
            }[event.event_type]

        es_temp = (not is_canary) and (
            self.es_temporal(ruta_origen)
            or self.es_temporal(ruta_destino))

        if es_temp:
            return

        if event.event_type == "created":
            nuevo_hash = self.calcular_hash(ruta_origen)
            if nuevo_hash:
                self.hashes[ruta_origen] = nuevo_hash
                accion = "CREADO"

        elif event.event_type == "modified":
            hash_previo = self.hashes.get(ruta_origen)
            nuevo_hash = self.calcular_hash(ruta_origen)
            if not nuevo_hash:
                return

            if hash_previo is None:
                # Si no estaba registrado antes, se guarda
                self.hashes[ruta_origen] = nuevo_hash
                alterado = True
                accion = "MODIFICADO - NUEVO REGISTRO"
            elif nuevo_hash != hash_previo:
                # El contenido realmente cambió
                self.hashes[ruta_origen] = nuevo_hash
                alterado = True
                accion = "MODIFICADO"
            else:
                # El evento se disparó, pero el contenido binario es idéntico
                accion = "SIN CAMBIOS DE CONTENIDO"

        elif event.event_type == "deleted":
            hash_previo = self.hashes.pop(ruta_origen, "Desconocido")
            alterado = True
            accion = "ELIMINADO"

        elif event.event_type == "moved":
            # Transferimos el hash de la ruta vieja a la nueva sin tener que recalcularlo
            hash_movido = self.hashes.pop(ruta_origen, None)
            if not hash_movido:
                hash_movido = self.calcular_hash(ruta_destino)

            if hash_movido:
                self.hashes[ruta_destino] = hash_movido

            hash_previo = hash_movido
            nuevo_hash = hash_movido
            alterado = True

            same_dir = os.path.dirname(ruta_origen) == os.path.dirname(ruta_destino)
            ext_origen = os.path.splitext(ruta_origen)[1]
            ext_destino = os.path.splitext(ruta_destino)[1]

            if same_dir and ext_origen != ext_destino:
                accion = "CAMBIO DE EXTENSIÓN"
            elif same_dir:
                accion = "RENOMBRADO"
            else:
                accion = "MOVIDO"

        else: return

        ruta_aux = ruta_destino or ruta_origen

        if not is_canary and alterado and self.umbral_excedido(ruta_aux):
            riesgo = "MEDIO"
            motivo = f"Umbral de {self.umbral_archivos} archivos modificados alcanzado en {self.ventana_segundos}s"

        #Estructura del mensaje almacenado en el log
        partes_hash = []
        if hash_previo is not None:
            partes_hash.append(f"SHA-256 previo = {hash_previo}")
        if nuevo_hash is not None:
            partes_hash.append(f"SHA-256 nuevo = {nuevo_hash}")

        partes_ruta = []
        if ruta_origen is not None:
            partes_ruta.append(ruta_origen)
        if ruta_destino is not None:
            partes_ruta.append(f"-> {ruta_destino}")

        registro_log = [f"[{riesgo}] [{accion}] {motivo}"]

        if partes_ruta:
            registro_log.append(f"{' '.join(partes_ruta)}")

        if partes_hash:
            registro_log.append(f"{' | '.join(partes_hash)}")

        info_log = " | ".join(registro_log)

        if riesgo in ("MEDIO", "ALTO"):
            logging.warning(info_log)
        else:
            logging.info(info_log)
 
    def umbral_excedido(self, ruta):
        ahora = time.monotonic()
        limite = ahora - self.ventana_segundos

        self.ventana_eventos.append((ahora, ruta))
        nueva_lista = []
        for t, r in self.ventana_eventos:
            if t >= limite:
                nueva_lista.append((t, r))
        self.ventana_eventos = nueva_lista  # Deja sólo los registros <=10s de antigüedad

        archivos_unicos = set() # Creación de set de rutas, para contar sólo los archivos distintos
        for t, r in self.ventana_eventos:
            archivos_unicos.add(r)

        return len(archivos_unicos) >= self.umbral_archivos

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
