import time
import configparser
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class MyHandler(FileSystemEventHandler):

        def __init__(self):
           config = configparser.ConfigParser()
           config.read(archivo_config, encoding="utf-8")
           self.watchDirectory = config["RUTAS"]["carpeta_vigilada"]

        def on_any_event(self, event):

           if event.is_directory and event.src_path == self.watchDirectory:
              return

           if event.event_type == "created":
               print("Creado:", event.src_path)

           if event.event_type == "modified":
               print("Modificado:", event.src_path)

           if event.event_type == "deleted":
               print("Eliminado:", event.src_path)

           if event.event_type == "moved":
               print("Movido:", event.src_path)

handler = MyHandler()
observer = Observer()
observer.schedule(handler, path=handler.watchDirectory, recursive=True)
observer.start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    observer.stop()
observer.join()
