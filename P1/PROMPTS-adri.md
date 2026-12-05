# Prompts utilizados - Adriana (Ejercicio 5)

## Diseño de la arquitectura multi-contenedor (API + FFmpeg)

* **Prompt 1:**
  > Hagamos lo primero, volumen compartido /data + micro-servidor HTTP en el contenedor FFmpeg. ¿Es más fácil hacerlo así o con solo volumen compartido /data con cola/polling de archivos?

* **Prompt 2:**
  > Pero `server.py` lo tengo que crear de 0?

* **Prompt 3:**
  > Esto es `ffmpeg_utils.py`: [código de `P1/services/ffmpeg_utils.py`]

---

## Configuración de Docker Compose y resolución de errores

* **Prompt 4:**
  > He hecho los cambios y me sale esto: `no configuration file provided: not found`

* **Prompt 5:**
  > Es que no hay ningún `docker-compose`, ¿tengo que hacerlo yo otra vez? [captura de la estructura de archivos de `P1`]

* **Prompt 6:**
  > [Captura de los logs de Docker mostrando `practice1-ffmpeg exited with code 0`]

* **Prompt 7:**
  > ¿Mejor no? [captura de `docker compose up --build` donde `practice1-ffmpeg` seguía cerrándose tras imprimir la versión]

* **Prompt 8:**
  > `Get-Content .\ffmpeg\Dockerfile` [salida del Dockerfile mostrando `CMD ["ffmpeg", "-version"]`]

* **Prompt 9:**
  > ¿Así? Ya ha terminado, ¿no? [captura con ambos contenedores activos]

---

## Depuración de los endpoints `/image/resize` e `/image/chroma`

* **Prompt 10:**
  > Ojo que he hecho un resize y me ha saltado error en la terminal: `NameError: name 'os' is not defined. Did you forget to import 'os'`

* **Prompt 11:**
  > [Captura de terminal verificando `POST /resize` con respuesta `200 OK` entre `practice1-ffmpeg` y `practice1-api`]

* **Prompt 12:**
  > Ojo, con el chroma me ha salido esto: `POST /image/chroma HTTP/1.1 500 Internal Server Error`

* **Prompt 13:**
  > Este es `main.py`: [código completo de `P1/app/main.py`]

* **Prompt 14:**
  > `FFmpeg chroma subsampling failed: [Errno 2] No such file or directory: 'ffprobe'`

## Ejercicio 6: Implementación y depuración de `POST /battle` (JPEG vs JPEG2000)

* **Prompt 16:**
  > Vale, ahora seguimos con el ej6: `POST /battle` [...] ¿Qué tengo que hacer?

* **Prompt 17:**
  > ¿Puedes explicarme y traducirme este ejercicio? `POST /battle` [...]

* **Prompt 18:**
  > ¿Puedes ayudarme a crear el endpoint? Supongo que te tendré que mandar lo del seminario 1 si ya no lo tienes

* **Prompt 19:**
  > [Código completo del Seminario 1 (Ejercicio 9), `P1/services/metrics.py` y `P1/ffmpeg/server.py`]

* **Prompt 20:**
  > `PS C:\Users\Usuario\Desktop\LabsSCAV> docker compose up --build` -> `no configuration file provided: not found`

* **Prompt 21:**
  > `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`

* **Prompt 22:**
  > He tenido este error en el header: `JPEG vs JPEG2000 battle failed: Server error '500 Internal Server Error' for url 'http://ffmpeg:8001/battle'`

* **Prompt 23:**
  > [Respuesta JSON de error 500 tras actualizar `run_codec_battle`]

* **Prompt 24:**
  > `JPEG vs JPEG2000 battle failed: FFmpeg worker error (500): {"detail": "name 'os' is not defined"}`

* **Prompt 25:**
  > ¡Bien! Este es el output que tenemos: [salida JSON con `200 OK` de `POST /battle` comparando JPEG y JPEG2000]

---

## Documentación de entrega

* **Prompt 26:**
  > ¿Puedes hacer un `prompts-adri.md` por favor?

  