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

## Ejercicio 7: Tests automatizados y cobertura con `pytest-cov` en Docker

* **Prompt 27:**
  > ¿Puedes explicarme el ejercicio 7? `7) Tests: Let the AI generate tests for every endpoint (FastAPI TestClient)...`

* **Prompt 28:**
  > Tengo ya una carpeta de tests que tiene dentro: [captura de la carpeta `tests/`]

* **Prompt 29:**
  > [Contenido de `test_api.py`, `Dockerfile` y `.dockerignore`]

* **Prompt 30:**
  > `ModuleNotFoundError: No module named 'P1'` al ejecutar `docker compose run --rm api pytest P1/tests --cov=P1/app --cov=P1/services --cov-report=term-missing`

* **Prompt 31:**
  > `FAILED P1/tests/test_ffmpeg_utils.py::test_resize_invokes_ffmpeg - httpx.HTTPStatusError: Server error '500 Internal Server Error' for url 'http://ffmpeg:8001/resize'`

* **Prompt 32:**
  > Pero no entiendo, o sea, ¿ahora tengo que hacer una captura de la terminal? ¿Y después corregir? ¿Tengo que añadir una `justificacion.txt`?

* **Prompt 33:**
  > Y actualiza el `prompts-adri` [captura final con `33 passed` y `90%` de cobertura]

## Ejercicio 7: Test generado por IA que fallaba y cómo se arregló

* **Test que fallaba:** `test_resize_invokes_ffmpeg` en `P1/tests/test_ffmpeg_utils.py`.
* **Por qué estaba mal:** El test fue generado inicialmente cuando `FFmpegUtils.resize()` ejecutaba FFmpeg de forma local mediante `subprocess.run`, por lo que hacía *mock* de `subprocess.run` y pasaba rutas ficticias (`"in.png"`, `"out.png"`). Al migrar a la arquitectura multi-contenedor, la variable de entorno `FFMPEG_SERVICE_URL=http://ffmpeg:8001` está definida dentro del contenedor `api`, haciendo que `resize()` intentara enviar una petición HTTP real al contenedor `ffmpeg` con un archivo inexistente y devolviendo `500 Internal Server Error`.
* **Cómo se arregló:** Se añadió `codec.service_url = None` al inicio del test para desactivar la delegación HTTP y probar correctamente el *fallback* local con `subprocess.run`, logrando que la suite completa pasara (`33 passed`) con un **90 % de cobertura**.
---

## Documentación de entrega

* **Prompt 34:**
  > ¿Puedes hacer un `prompts-adri.md` por favor?

  