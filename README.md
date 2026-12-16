# SyA_Final2026

Desarrollo de un sistema de detección temprana de Ransomware basado en comportamiento

## 1.Características del programa
Este script supervisa en tiempo real, como proceso ejecutándose en segundo plano, un directorio específico en busca de cambios en los archivos del mismo (creación, modificación, eliminación o movimiento) y registra cada evento en un archivo de log.

## 2.Instalación y configuración inicial
### 2.1.Requisitos previos
- **Sistema operativo compatible:** Linux.
- **Intérprete:** Python 3.14.10 o superior.
- **Dependencias necesarias:** watchdog.
- **Permisos de lectura:** sobre el directorio a monitorear.
- **Permisos de escritura:** sobre la carpeta donde se almacenará el archivo de log.
- **(Opcional)** Git.

### 2.2.Instalación
1. Descargar o copiar el script y su archivo de configuración en una ruta accesible.
	- **Opción A:** clonar el repositorio.

	~~~bash
	git clone <url del repositorio> <ruta del directorio que lo contendrá>
	cd <ruta del directorio>
	~~~

	- **Opción B:** descargar directamente el script y el archivo config.ini y almacenarlo en un directorio.

2. Instalar las dependencias necesarias para asegurar la correcta ejecución del script.

~~~bash
pip install watchdog #Comando de instalación de la librería requerida
~~~

## 2.3.Configuración
1. Configurar las rutas y parámetros de monitoreo. Las aspectos a definir son:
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

## 4.Instrucciones de ejecución


## 5.Interpretación del archivo de log
Cada evento detectado se guarda como una línea nueva en el archivo de log con la siguiente estructura:

~~~
[FECHA][HORA] - INFO - [RIESGO] [EVENTO] [MOTIVO] [RUTA] [HASHES]
~~~

Siendo:
- **[FECHA], [HORA]**: la identificación temporal de cuándo ocurrió el evento.
- **[RIESGO]**: el nivel de alerta detectado. Puede ser: Alto, Medio o Bajo.
- **[EVENTO]**: el tipo de evento que ocurrió. Puede ser: Creado, Modificado, Modificado - Nuevo Registro, Sin cambios de contenido, Movido, Renombrado, Cambio de extensión o Eliminado.
- **[MOTIVO]**: breve explicación sobre el nivel de riesgo asignado.
- **[RUTA]**: muestra la ruta afectada por el evento.
- **[HASHES]**: muestra los hashes SHA-256 previo y nuevo para verificar los cambios de contenido.

# 6. Interpretación de los niveles de riesgo

| Nivel | Criterio de clasificación  |
| --- | --- |
| BAJO | Eventos en archivos comunes que no alcanzan el umbral de alerta. |
| MEDIO | El número de archivos diferentes modificados alcanza el umbral dentro de la ventana configurada. |
| ALTO | Se detecta una modificación, eliminación o cambio de nombre del archivo señuelo. |

## 7.Problemas comunes

La ruta por defecto /var/log/archivo_log.txt suele requerir permisos de administrador (sudo). Si la ejecución del script se realiza con un usuario sin privilegios, modifique el archivo_log en config.ini a una ruta con permisos de escritura (por ejemplo, ./logs/archivo_log.txt).
