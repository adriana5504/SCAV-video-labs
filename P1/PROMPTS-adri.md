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

---

## Documentación de entrega

* **Prompt 15:**
  > ¿Puedes hacer un `prompts-adri.md` por favor?

  