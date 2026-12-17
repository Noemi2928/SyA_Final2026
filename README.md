# Manual de Usuario

Desarrollo de un sistema de detección temprana de ransomware basado en comportamiento.

## 1.Características del programa
Este script supervisa en tiempo real, como proceso ejecutándose en segundo plano, un directorio específico en busca de cambios en los archivos del mismo (creación, modificación, eliminación o movimiento) y registra cada evento en un archivo de log.

## 2.Instalación y configuración inicial
### 2.1.Requisitos previos
- **Sistema operativo compatible:** Linux.
- **Intérprete:** Python 3.14.10 o superior.
- **Dependencias necesarias:** watchdog.
- **Permisos de lectura:** sobre el directorio a monitorear.
- **Permisos de escritura:** sobre la carpeta donde se almacenará el archivo de log.
- **Permisos de ejecución:** sobre el archivo que iniciará la ejecución en segundo plano.
- **(Opcional)** Git.

### 2.2.Instalación
1. Descargar o copiar el script, el gestor y su archivo de configuración en una ruta accesible.
	- **Opción A:** clonar el repositorio.

	~~~bash
	git clone <url del repositorio> <ruta del directorio que lo contendrá>
	cd <ruta del directorio>
	~~~

	- **Opción B:** descargar directamente el script `watchHandler`, el gestor `wh_service` y el archivo `config.ini` y almacenarlo en un directorio.

2. Instalar las dependencias necesarias para asegurar la correcta ejecución del script.

~~~bash
pip install watchdog #Comando de instalación de la librería requerida
~~~

### 2.3.Configuración
1. Configurar las rutas y parámetros de monitoreo. Los aspectos a definir son:
- `carpeta_vigilada`: ruta al directorio que será monitoreado. Debe existir previamente antes de iniciar el script. Si no se especifica su valor por defecto es **"./files"**.
- `archivo_log`: ruta en donde se almacenará el archivo de log (debe incluir el nombre que llevará dicho archivo). No puede estar dentro de `carpeta_vigilada` y si no existe se crea automáticamente en la ruta **"/var/log/archivo_log.txt"**.
- `archivo_canary`: nombre que llevará el archivo señuelo que se creará dentro de `carpeta_vigilada`. Se recomienda utilizar `.` al inicio del nombre.
- `umbral_archivos`: cantidad mínima de archivos alterados dentro de la ventana de tiempo definida en `ventana_segundos` para elevar el riesgo de la alerta. Debe ser mayor o igual a **1** y su valor por defecto es **5**.
- `ventana_segundos`: intervalo de tiempo en segundos para evaluar la frecuencia de las moficaciones. Debe ser mayor o igual a **1** y su valor por defecto es **10**.

La personalización de los parámetros puede ser parcial, total o nula, según las necesidades del usuario. Si se desea utilizar los valores por defecto se deben dejar dichas secciones del archivo `config.ini` en blanco. Por ejemplo:

~~~ini
[RUTAS]
carpeta_vigilada = ./mi_carpeta #Ruta personalizada
archivo_log=                    #Valor por defecto 
~~~

## 3.Instrucciones de ejecución

Ubicarse en el directorio del proyecto y ejecutar el gestor (`wh_service`) pasando la acción deseada como argumento:

```bash
./wh_service <accion>
```

Para consultar la ayuda integrada directamente desde la terminal:

```bash
./wh_service -h
```

---

### ⚙️ 3.1.Opciones Disponibles

| Acción | Comando | Descripción |
| :--- | :--- | :--- |
| **`start`** | `./wh_service start` | Inicia el monitor en segundo plano desvinculado de la terminal actual. Calcula los hashes SHA-256 iniciales y comienza a registrar eventos. |
| **`stop`** | `./wh_service stop` | Busca el proceso activo y le envía una señal de interrupción controlada (`SIGINT`) para cerrar el observador y guardar el estado en el log antes de salir. |
| **`status`** | `./wh_service status` | Verifica mediante `ps` si el proceso está activo, indicando si se encuentra **INICIADO** (junto con su PID) o **DETENIDO**. |
| **`restart`** | `./wh_service restart` | Detiene el servicio si está en ejecución y lo vuelve a iniciar tras una breve pausa. Útil después de modificar `config.ini`. |
| **`enable`** | `./wh_service enable` | Registra el servicio en el `crontab` del usuario (`@reboot`) para que arranque automáticamente cada vez que se encienda o reinicie el sistema. |
| **`disable`** | `./wh_service disable` | Elimina la tarea programada del `crontab`, desactivando el arranque automático del servicio. |
| **`logs`** | `./wh_service logs` | Lee la ruta del log desde `config.ini` y muestra los eventos en tiempo real (`tail -f`). Presiona `Ctrl + C` para salir de la vista sin detener el servicio. |

---

### 💡 3.2.Flujo de Trabajo Recomendado


1. **Iniciar el monitoreo:**
   ```bash
   ./wh_service start
   ```
2. **Verificar que esté corriendo:**
   ```bash
   ./wh_service status
   ```
3. **Supervisar actividad en vivo:**
   ```bash
   ./wh_service logs
   ```
4. *(Opcional)* **Habilitar arranque automático con el sistema:**
   ```bash
   ./wh_service enable
   ```

## 4.Interpretación del archivo de log

### 4.1.Estructura de los registros
Cada evento detectado se guarda como una línea nueva en el archivo de log con la siguiente estructura:

~~~
[FECHA][HORA] - [INFO] - [RIESGO] [EVENTO] [MOTIVO] [RUTA] [HASHES]
~~~

Siendo:
- **[FECHA], [HORA]**: la identificación temporal de cuándo ocurrió el evento.
- **[INFO]**: nivel de registro. Se define como **INFO** para eventos de bajo riesgo o **WARNING** para eventos de riesgo medio o superior.
- **[RIESGO]**: el nivel de alerta detectado. Los criterios de clasificación pueden consultarse en la **sección 4.2**.
- **[EVENTO]**: el tipo de evento que ocurrió. Los diferentes valores que puede adoptar se detallan en la **sección 4.3**.
- **[MOTIVO]**: breve explicación sobre el nivel de riesgo asignado.
- **[RUTA]**: muestra la ruta afectada por el evento.
- **[HASHES]**: muestra los hashes SHA-256 previo y nuevo para verificar los cambios de contenido.

### 4.2.Clasificación de los niveles de riesgo

| Nivel | Criterio de clasificación  |
| :--- | :--- |
| `BAJO` | Eventos en archivos comunes que no alcanzan el umbral de alerta. |
| `MEDIO` | El número de archivos diferentes modificados alcanza el umbral dentro de la ventana configurada. |
| `ALTO` | Se detecta una modificación, eliminación o cambio de nombre del archivo señuelo. |

### 4.3.Tipos de eventos
| Tipo de evento | Explicación |
| :--- | :--- |
| `CREADO` | Se creó un nuevo archivo dentro de la carpeta monitoreada. |
| `MODIFICADO` | El contenido de un archivo ya registrado cambió respecto a su hash SHA-256 previo. |
| `MODIFICADO - NUEVO REGISTRO` | Se modificó un archivo que aún no tenía hash previo en memoria, por lo que se incorpora al seguimiento. |
| `SIN CAMBIOS DE CONTENIDO` | El sistema disparó un evento de modificación, pero el hash SHA-256 actual coincide exactamente con el anterior. |
| `CAMBIO DE EXTENSIÓN` | Se modificó la extensión del archivo dentro del mismo directorio. |
| `RENOMBRADO` | Se cambió el nombre del archivo dentro del mismo directorio conservando su extensión original. |
| `MOVIDO` | El archivo fue trasladado a otro subdirectorio dentro o fuera de la ruta de origen. |
| `ELIMINADO` | Se eliminó un archivo de la carpeta monitoreada. |

## 5.Problemas comunes
### Permisos y ejecución
- La ruta por defecto para el archivo del log **/var/log/archivo_log.txt** suele requerir permisos de administrador (`sudo`). Si la ejecución del script se realiza con un usuario sin privilegios, se recomienda que se modifique el `archivo_log` en `config.ini` a una ruta con permisos de escritura (por ejemplo, **./logs/archivo_log.txt**).
- El archivo `wh_service` requiere de permisos de ejecución para su utilización. Los mismos pueden agregarse ejecutando el comando `chmod +x wh_service`.
### Arranque, rutas y configuración
- Al iniciar, `watchHandler.py` comprueba que exista el directorio de `carpeta_vigilada`. Si no existe, `wh_service start` indicará que intentó iniciar el proceso pero que no quedó activo. Cree la carpeta previamente o corrija su ruta en `config.ini`.
- El registro de eventos no puede ubicarse dentro del directorio a monitorear. Si se configura allí, el programa abortará al iniciar. Asegúrese que la ruta de `archivo_log` sea externa a la ruta de `carpeta_vigilada`.
- Para utilizar los valores por defecto asegúrese que las secciones correspondientes dentro de `config.ini` estén vacías. Si dichos valores no son numéricos o menores a 1 también se utilizarán los valores por preestablecidos.
- El campo `archivo_canary` dentro de `config.ini` debe indicarse sólo como nombre de archivo, sin rutas ni barras separadoras.
### Registros, detección e inicio automático
- Si ejecuta `./wh_service logs` antes de iniciar el monitoreo por primera vez, el gestor avisará que el archivo de log aún no fue creado. Inicie primero el servicio con `./wh_service start`.
- El monitor ignora archivos temporales habituales (como aquellos terminados en **~**, **.swp**, **.swo**, **.tmp** o **.bak**, o que comienzan con **.goutputstream-**), por lo que guardados intermedios o archivos de respaldo temporales de editores no generan eventos propios.
- La opción enable registra una tarea `@reboot` en el **crontab** del usuario actual apuntando a la ruta absoluta de `wh_service`. Si mueve los archivos del proyecto a otra ubicación después de activarlo, ejecute `./wh_service disable` desde la ruta anterior y luego `./wh_service enable` desde la nueva.
