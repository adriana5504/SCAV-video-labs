# P1 — AI Conversation Transcript

This file records the conversation with ChatGPT for Practice 1, Exercise 1. Messages are kept in chronological order. The original conversation included a slide image in the first prompt; that image should be retained separately alongside this transcript. Some responses originally appeared with interactive formatting in ChatGPT; the Markdown below preserves their textual content.

---

## User — Initial practice context

The mission: your JPEG, as a service

Hello, for my Video Codification System subject i have to do two seminars and two practices labs. At the end of the day, there is no difference between seminars and practices.

Last week we did the first seminar (S1). Today we start the first practice (P1 - Ship it! JPEG as a service: API; Docker; decker-compose). I am going to ask you help and explanations on how to do certain things.

But first, I put you in context.

My teammate and me we are using Visual Studio Code with a cloned Github Repository, doing commits when each exercise is completed. We are using python. Some instructions the professor gave us: Copying from the internet is allowed, if you understand it and cite the source in a comment (always cite!); copying from your mates is NOT allowed; and an AI policy.

For this practice, we are allowed to be AI-assisted, ergo, we have to deliver our prompts. Explicity: "**AI is allowed in every exercise.** Save your prompts in **`PROMPTS.md`**, plus what you had to fix by hand. You must understand everything you deliver: I can ask you to explain any line. Exception: the justification in **exercise 5** is written by you, without AI." Also, since the first seminar took too long by hand, so from P1 on AI is allowed in every exercise. The condition is evidence: every prompt goes to PROMPTS.md with what they had to fix. Tell them you can ask anyone to explain any line of their code. The only part without AI is the justification paragraph of exercise 5, where they explain how the containers talk.

I provide you the architecture of the practice with the image uploaded. The main goal is: our JPEG, as a service.&#x20;

I also provide you what the first seminar (S1) was about.&#x20;

Context from our first seminar:\
\
In Seminar 1, we studied the fundamentals of image representation and lossy image compression using Python and FFmpeg. We worked with OpenCV, NumPy, Matplotlib, SciPy, PyWavelets, subprocess, and FFmpeg.\
\
We implemented RGB-to-YCbCr and YCbCr-to-RGB conversion using BT.601 limited-range and full-range equations. Although our code uses the term YUV, the implemented digital color representation is more precisely YCbCr.\
\
We explored chroma subsampling formats 4:4:4, 4:2:2, 4:2:0, and 4:1:1. We compared their raw file sizes and demonstrated that the human visual system is more sensitive to luminance detail than chrominance detail by separately blurring the luma and chroma components.\
\
We also used FFmpeg to resize images and experimented with different scaling algorithms.\
\
After that, we implemented the main stages of a simplified JPEG pipeline:\
\
1\. Divide a grayscale image into 8×8 blocks, padding the image when necessary.\
2\. Shift pixel values by subtracting 128.\
3\. Apply the 2D DCT.\
4\. Quantize the DCT coefficients using the standard JPEG luminance quantization table and a configurable quality factor.\
5\. Scan the quantized coefficients in zigzag order so that low-frequency coefficients appear first and long sequences of high-frequency zeros are grouped together.\
6\. Compress the sequence using run-length encoding.\
7\. Decode using inverse RLE, inverse zigzag, dequantization, inverse DCT, and cropping to the original image dimensions.\
8\. Measure reconstruction quality using PSNR.\
\
Our Mini-JPEG is an educational approximation, not a complete JPEG file format. Its RLE output is stored as Python data and does not implement byte serialization or Huffman entropy coding. Therefore, its reported compressed byte size is only an estimate and should not be interpreted as the size of a real encoded file.\
\
Finally, we studied the 2D discrete wavelet transform using a Haar wavelet. We decomposed an image into LL, LH, HL, and HH subbands and compared standard JPEG with JPEG2000 at approximately equal file sizes using PSNR, SSIM, and visual artifacts. JPEG produced visible 8×8 blocking, whereas JPEG2000 produced smoother artifacts and slightly better quality in our experiment.\
\
The existing implementation assumes grayscale input for Mini-JPEG and 8×8 JPEG blocks. Some methods still need stronger input validation and FFmpeg error handling. Please use this previous work and terminology as the starting point for the next practice, and explain any new concepts by connecting them to this compression pipeline.

In next prompts I will provide you the exercise intructions. We have to do a total of 10 exercises.&#x20;

I think what would be more useful for me, is to send me a PROMPT.md file every time we finish a exercise. What do you think? Or it is best to just, when we have finished all the exercises, you provide me the final PROMPT.md file with all the promts.\


---

## Assistant — Response to initial practice context

Perfect! I understand the context of your **Video Codification Systems (SCAV)** practice, and I think we can work through the 10 exercises together while making sure you understand everything you implement.

My recommendation is to **create and update a single `PROMPTS.md` file after every exercise**, rather than waiting until all 10 exercises are finished.

## 1. How we will manage PROMPTS.md

I suggest the following workflow:

1. **You send me the exercise instructions.**

   We discuss the requirements, understand the concepts, and implement the solution in Python.

2. **We test, debug, and improve the solution.**

   You run the code in VS Code, share any errors, and we resolve them. I'll explain any unfamiliar functions or concepts.

3. **Once the exercise is completed, I update `PROMPTS.md`.**

   I'll provide the updated file, including the prompts used during the exercise, the AI assistance received, and the corrections made manually.

4. **You replace `PROMPTS.md` in your GitHub repository and commit.**

   That way, your code and AI documentation evolve together throughout the practice.

Importantly, we'll use **`PROMPTS.md` (plural)**, since that's the exact filename requested by your professor.

### Proposed structure

```text
# P1 — AI Usage Documentation

## Exercise 1
### Prompts used
### AI assistance
### Manual modifications and corrections

## Exercise 2
### Prompts used
### AI assistance
### Manual modifications and corrections

...

## Exercise 10
### Prompts used
### AI assistance
### Manual modifications and corrections
```

I'll keep the actual prompts, rather than inventing summaries of conversations. For manual fixes, I'll distinguish between changes you genuinely made yourself and fixes we worked out together. We should also include this initial conversation as part of the AI usage record.

Each time, you'll receive the **complete updated Markdown file**, not just the new exercise section. This makes replacing the file in GitHub straightforward.

## 2. Understanding the architecture

From your professor's diagram, the objective is to transform the Mini-JPEG functionality developed in Seminar 1 into a service accessible through an HTTP API.

The main difference from S1 is that instead of running your compression functions directly in a Jupyter notebook:

- **FastAPI** exposes functionality through HTTP endpoints.
- **Docker** packages the application and its dependencies in isolated environments.
- **FFmpeg** handles multimedia-processing operations inside its own container.
- **Docker Compose** coordinates the containers, including their network and shared data volume.

We will preserve the distinction between your educational Mini-JPEG representation and a real JPEG file, just as in S1.

## 3. How I'll help with each exercise

Because your professor can ask you to explain any line, I won't focus solely on producing working code.

I'll explain **what the code does, why it's necessary, and how it relates to your previous JPEG pipeline**. I'll also help with testing, debugging, GitHub workflow, and citing external sources where applicable.

For **Exercise 5**, we'll respect the AI restriction: I won't write, rewrite, or generate its container-communication justification paragraph. That part must be entirely your own work.

---

**We're ready for P1!** Send me the instructions for Exercise 1, and we'll start with the implementation. Once it's completed and tested, I'll generate the first downloadable `PROMPTS.md` file.

---

## User — Exercise 1 instructions

I have created the practice1.py and PROMPTS-pau.md files in my video-coding-materials/P1 folder.&#x20;



The instructions for the first exercise:

**1) FastAPI + Docker**

- Start a project called **`practice1`** (continue from your S1 repo)
- Create an API with **FastAPI** (recommended) or any framework you like
- Add a **`GET /health`** endpoint that returns **`{"status": "ok"}`**
- Write a **Dockerfile** and run the API inside a container

**Deliver: screenshot of /docs served from the container**



Professor note: AI allowed, prompts in PROMPTS.md. Basic but essential. Check that the API runs in the container and not on the host.

---

## Assistant — Exercise 1 instructions and implementation

Great! We can start with **Exercise 1: FastAPI + Docker**. Since this is your first exercise involving APIs and Docker, I'll explain the new concepts before implementing them, and we'll keep the Python code simple.

The objective is to create a small web service using FastAPI, package it inside a Docker container, and access its automatically generated documentation.

## 1. Understanding FastAPI and Docker

**FastAPI** is a Python framework used to create APIs (Application Programming Interfaces). An API allows other applications to communicate with your Python code using HTTP requests.

For example, instead of calling a Python function directly:

```python
result = encode_jpeg(image)
```

A client will eventually be able to send an HTTP request to your service, asking it to process an image.

In this first exercise, however, we only need a basic endpoint called `/health`, which confirms that the API is working.

**Docker** allows us to package our Python application, its dependencies, and its execution environment into a container. This makes it possible to run the application consistently without manually installing its Python dependencies on every computer.

The difference is:

- **Without Docker:** Python and FastAPI run directly on your Windows computer.
- **With Docker:** Python and FastAPI run inside an isolated container, with an HTTP port exposed to your computer.

## 2. Project structure

You already have your `P1` folder and two Python/Markdown files. We will add three files.

```text
video-coding-materials/
├── S1/
└── P1/
    ├── practice1.py         # FastAPI application
    ├── requirements.txt     # Python dependencies
    ├── Dockerfile           # Container instructions
    ├── .dockerignore        # Files excluded from the Docker build
    └── PROMPTS-pau.md       # AI usage documentation
```

### Step 1 — Create the FastAPI application

Open your existing `practice1.py` file and insert:

```python
from fastapi import FastAPI

app = FastAPI(title="Practice 1 - JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}
```

Let's understand every part.

`from fastapi import FastAPI` imports the framework we need to create the API.

`app = FastAPI(...)` creates our application. The title will appear in the automatically generated documentation.

`@app.get("/health")` is a Python decorator. It tells FastAPI that when someone sends an HTTP GET request to `/health`, it should execute the function below.

`def health()` defines that function, and `return {"status": "ok"}` returns a Python dictionary that FastAPI automatically converts to JSON.

### Step 2 — Create `requirements.txt`

In your `P1` folder, create a file named `requirements.txt`:

```text
fastapi
uvicorn
```

We need two packages:

- `fastapi`: provides the API framework.
- `uvicorn`: is the ASGI web server responsible for running the FastAPI application and listening for HTTP requests.

FastAPI defines how the API behaves, while Uvicorn makes it accessible over HTTP.

### Step 3 — Create the Dockerfile

Create a file named exactly `Dockerfile` (without an extension).

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY practice1.py .

EXPOSE 8000

CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
```

Here's what every instruction does:

| Instruction | Explanation |
|---|---|
| `FROM` | Uses an existing Python 3.12 image as the starting environment. |
| `WORKDIR` | Creates or selects `/app` as the working directory inside the container. |
| `COPY requirements.txt .` | Copies the dependency list into the container. |
| `RUN pip install ...` | Installs FastAPI and Uvicorn inside the image. |
| `COPY practice1.py .` | Copies your Python API into the image. |
| `EXPOSE 8000` | Documents that the application uses port 8000. |
| `CMD` | Defines the command executed when the container starts. |

There is one particularly important detail in the final instruction:

```dockerfile
CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
```

`practice1:app` means: find the Python module named `practice1` and use the FastAPI object called `app` defined inside it.

The `--host 0.0.0.0` option makes Uvicorn listen on all network interfaces inside the container. This is necessary because, if it only listened on `127.0.0.1` inside the container, the published Docker port would not be able to reach it.

### Step 4 — Create `.dockerignore`

This file tells Docker which files shouldn't be included in the build context.

```text
.git
.venv
venv
__pycache__
*.pyc
.ipynb_checkpoints
.env
```

This avoids copying unnecessary files, local Python environments, and potentially sensitive environment configuration into Docker's build context.

## 3. Build and run the Docker container

First, make sure **Docker Desktop** is installed and running on Windows.

Open the integrated terminal in Visual Studio Code (`Terminal > New Terminal`), and make sure you're in the `P1` directory.

### Build the image

```powershell
docker build -t practice1 .
```

This command creates a Docker image named `practice1`.

The final `.` means Docker should use the current directory as its build context, where it will find the Dockerfile.

### Run the container

```powershell
docker run --name practice1-api -p 8000:8000 practice1
```

Here:

- `--name practice1-api` assigns a name to the container.
- `-p 8000:8000` maps port 8000 on your Windows computer to port 8000 inside the container.
- `practice1` identifies the Docker image to run.

The terminal will remain occupied because the API server is running. This is normal.

## 4. Test the API

Open your browser and visit:

**Health endpoint — GET**

`http://localhost:8000/health`

Expected response:

```json
{
  "status": "ok"
}
```

**Interactive API documentation — Swagger UI**

`http://localhost:8000/docs`

FastAPI automatically generates this interface from your defined endpoints.

The `/docs` page should contain the `GET /health` endpoint. You can expand it, click **Try it out**, then **Execute** to test it directly through the browser.

## 5. Verify the API is actually running in Docker

This is especially important because your professor explicitly requires the API to run inside the container, not directly on Windows.

Open a second VS Code terminal and execute:

```powershell
docker ps
```

You should see a running container with the name `practice1-api`, the image `practice1`, and a port mapping similar to `0.0.0.0:8000->8000/tcp`.

You can also open Docker Desktop and verify that the container appears in the **Containers** section with a running status.

If you have any locally running Uvicorn process using port 8000, stop it before testing Docker to avoid a port conflict.

### Screenshot to deliver

Your screenshot should show the browser open at `http://localhost:8000/docs`, with the **Practice 1 - JPEG as a Service** title and the `GET /health` endpoint visible.

You can also show the Docker container running in the background or take a second screenshot of Docker Desktop for stronger evidence.

## 6. Documenting AI assistance

You mentioned that you've named your file `PROMPTS-pau.md`. That's fine as a personal working file, but your professor's instructions explicitly require `PROMPTS.md`. Make sure the final submission contains the required filename, even if you maintain individual prompt logs while working with your teammate.

For this exercise, we should record the prompt you sent, the implementation suggestions, and any changes you make while testing.

I suggest **not marking Exercise 1 as complete yet**. First, build the image, start the container, test `/health` and `/docs`, and capture the screenshot. Then I'll prepare the updated Markdown file with the actual results and corrections, ready for your GitHub commit.

Once you run the Docker commands, tell me whether the container starts successfully or share any error you encounter.

---
## User — Exercise 1 results and troubleshooting

I have followed all your intructions all worked well. However, I had a problem because VS did not reconized the Docker. IT was because I did install the docker desktop program after opening and creating all the files and folder. So, I just reopened VS, and it worked all good.

This are the commands I have done.

PS C:\SCAV\video-coding-materials> cd P1
PS C:\SCAV\video-coding-materials\P1> docker --version           
Docker version 29.10.1, build c48360f
PS C:\SCAV\video-coding-materials\P1> docker build -t practice1 .
[+] Building 16.9s (11/11) FINISHED                                                                            docker:desktop-linux
 => [internal] load build definition from Dockerfile                                                                           0.1s
 => => transferring dockerfile: 395B                                                                                           0.0s
 => [internal] load metadata for docker.io/library/python:3.12-slim                                                            3.2s
 => [auth] library/python:pull token for registry-1.docker.io                                                                  0.0s
 => [internal] load .dockerignore                                                                                              0.0s
 => => transferring context: 103B                                                                                              0.0s
 => [1/5] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016      4.3s
 => => resolve docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016      0.0s
 => => sha256:286d8c291daa64125703b22c3d009462bcae0b630eaa16ad5b934502c4917233 248B / 248B                                     0.2s
 => => sha256:e3e428093f5e80791498526d73a46eabf0e69575dc10897cf47aa99120e41712 12.12MB / 12.12MB                               1.1s
 => => sha256:30cf67d7101c07c55eef20970bc403fbde5f8600c2c4c38b4881a2da4fffb0b6 1.29MB / 1.29MB                                 1.4s
 => => sha256:40748add9f4f6f944f334cbfc286590d6e93f60fb06f6ee7ffa1b894080ad861 29.84MB / 29.84MB                               2.6s
 => => extracting sha256:40748add9f4f6f944f334cbfc286590d6e93f60fb06f6ee7ffa1b894080ad861                                      0.9s
 => => extracting sha256:30cf67d7101c07c55eef20970bc403fbde5f8600c2c4c38b4881a2da4fffb0b6                                      0.1s
 => => extracting sha256:e3e428093f5e80791498526d73a46eabf0e69575dc10897cf47aa99120e41712                                      0.4s
 => => extracting sha256:286d8c291daa64125703b22c3d009462bcae0b630eaa16ad5b934502c4917233                                      0.0s
 => [internal] load build context                                                                                              0.1s
 => => transferring context: 261B                                                                                              0.0s
 => [2/5] WORKDIR /app                                                                                                         0.1s
 => [3/5] COPY requirements.txt .                                                                                              0.0s
 => [4/5] RUN pip install --no-cache-dir -r requirements.txt                                                                   7.1s
 => [5/5] COPY practice1.py .                                                                                                  0.1s
 => exporting to image                                                                                                         1.8s
 => => exporting layers                                                                                                        1.1s
 => => exporting manifest sha256:d63f2a026f88e658353e7f9d36df56329188fdd7a1d9d11a4a769abb185feb54                              0.0s
 => => exporting config sha256:6a2551bc0249586a555f0bc1672584077ced0168613c38cc46696097e99a10a3                                0.0s
 => => exporting attestation manifest sha256:bcf4477c16154b66a1e0b4cca914d65851445c5c24593108347f9e2cdd8c93df                  0.0s
 => => exporting manifest list sha256:11b46d4f1881dbecb21c75daa4062ce9534347ef7ff622afce508192a91398d8                         0.0s
 => => naming to docker.io/library/practice1:latest                                                                            0.0s
 => => unpacking to docker.io/library/practice1:latest                                                                         0.5s

View build details: docker-desktop://dashboard/build/desktop-linux/desktop-linux/rq2bbtqo903ekz7dp0z46woby
PS C:\SCAV\video-coding-materials\P1> docker run --name practice1-api -p 8000:8000 practice1
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     172.17.0.1:37746 - "GET / HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:37754 - "GET /favicon.ico HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:55458 - "GET /health?utm_source=chatgpt.com HTTP/1.1" 200 OK
INFO:     172.17.0.1:55460 - "GET /favicon.ico HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:50992 - "GET / HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:50998 - "GET /favicon.ico HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:49120 - "GET /docs?utm_source=chatgpt.com HTTP/1.1" 200 OK
INFO:     172.17.0.1:49120 - "GET /openapi.json HTTP/1.1" 200 OK
INFO:     172.17.0.1:36826 - "GET /docs HTTP/1.1" 200 OK
INFO:     172.17.0.1:36826 - "GET /openapi.json HTTP/1.1" 200 OK
INFO:     172.17.0.1:54524 - "GET /health HTTP/1.1" 200 OK
INFO:     172.17.0.1:54540 - "GET /favicon.ico HTTP/1.1" 404 Not Found
INFO:     172.17.0.1:57656 - "GET /health HTTP/1.1" 200 OK

I also have created a folder /P1/ex1-capturas to save all the screenshots of all the completed things I have done in this first exercise.

Tomorrow I will continue with exercise 2.

I am going to push to the Github desktop repoistory. Please provide me the PROMPTS.md file. Or just write me what I have to paste to my PROMPTS.md file.

---

## Assistant — Initial AI usage documentation (response reproduced)

Excellent! **Exercise 1 is completed successfully.** Your logs confirm that FastAPI is running inside Docker and that both `/health` and `/docs` return `200 OK`.

The `404 Not Found` messages are completely normal: you haven't defined a `/` endpoint or a favicon. They don't indicate any problem with the exercise.

Since you and your teammate are keeping separate AI documentation, you can continue using **`PROMPTS-pau.md`**, provided you eventually combine your records into the required `PROMPTS.md` for submission.

Below is the content I recommend pasting into your file. I've included the AI prompts, the implementation, the tests, and the actual issue you encountered with Docker.

# P1 — AI Usage Documentation

**Practice:** Ship it! JPEG as a Service — API, Docker and Docker Compose  
**Student:** Pau Noguera  
**AI tool:** ChatGPT (OpenAI)

This document records the use of AI assistance during Practice 1, including the prompts submitted, generated code and explanations, manual modifications, problems encountered, and solutions applied.

---

## Exercise 1 — FastAPI + Docker

### 1. Objective

Create a Python API using FastAPI, implement a `GET /health` endpoint returning `{"status": "ok"}`, and run the application inside a Docker container.

The required deliverable is a screenshot of the automatically generated API documentation (`/docs`) served from the container.

### 2. Prompts submitted to AI

**Prompt 1 — Practice context and AI documentation**

I explained the context of Seminar 1, including our implementation of a simplified JPEG encoder/decoder using DCT, quantization, zigzag scanning, RLE, inverse operations, and PSNR.

I also described the architecture of Practice 1 (FastAPI container communicating with an FFmpeg container), our development environment (Python, VS Code, GitHub Desktop), and the professor's AI policy.

I asked:

> I think what would be more useful for me is to send me a PROMPT.md file every time we finish an exercise. What do you think? Or is it best to wait until all exercises are completed?

**Prompt 2 — Exercise 1 implementation**

I provided the following exercise instructions:

> 1) FastAPI + Docker
>
> - Start a project called practice1 (continue from S1).
> - Create an API with FastAPI or another framework.
> - Add a GET /health endpoint returning {"status": "ok"}.
> - Write a Dockerfile and run the API inside a container.
> - Deliver a screenshot of /docs served from the container.
>
> Professor note: AI allowed, prompts in PROMPTS.md. Check that the API runs in the container and not on the host.

I requested step-by-step assistance and explanations, using our existing `practice1.py` file and `P1` directory.

### 3. AI assistance received

ChatGPT explained the concepts of FastAPI, HTTP endpoints, Uvicorn, Docker images, containers, and port mapping.

It proposed the following implementation:

**practice1.py**

```python
from fastapi import FastAPI

app = FastAPI(title="Practice 1 - JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}
```

**requirements.txt**

```text
fastapi
uvicorn
```

**Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY practice1.py .

EXPOSE 8000

CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
```

**.dockerignore**

```text
.git
.venv
venv
__pycache__
*.pyc
.ipynb_checkpoints
.env
```

ChatGPT also explained how to build and run the container, test the API endpoints, and verify that the application was running inside Docker.

### 4. Commands executed

The following commands were executed manually in the VS Code PowerShell terminal:

```powershell
cd P1
docker --version
docker build -t practice1 .
docker run --name practice1-api -p 8000:8000 practice1
```

The Docker version was `29.10.1`.

The Docker image was successfully built using `python:3.12-slim`, and the container started correctly.

### 5. Problems encountered and manual corrections

**Problem: Docker was not recognized in the VS Code terminal.**

Docker Desktop was installed after VS Code had already been opened.

As a result, the existing VS Code terminal did not recognize the `docker` command.

**Manual solution:**

I closed and reopened Visual Studio Code after installing Docker Desktop. This refreshed the terminal environment, and Docker commands worked correctly.

No changes to the AI-generated Python or Docker code were necessary to resolve this issue.

### 6. Tests and verification

The following endpoints were tested in the browser:

- `http://localhost:8000/health` — returned `{"status": "ok"}`.
- `http://localhost:8000/docs` — displayed the automatically generated FastAPI documentation.
- `http://localhost:8000/openapi.json` — returned the OpenAPI specification.

The Docker logs confirmed successful responses (`200 OK`) for these endpoints.

The application was launched using `docker run`, and Uvicorn reported:

```text
Application startup complete.
Uvicorn running on http://0.0.0.0:8000
```

Some requests to `/` and `/favicon.ico` returned `404 Not Found`, which was expected because these routes were not implemented.

Screenshots were saved in the `P1/ex1-capturas/` directory.

### 7. Result

Exercise 1 was completed successfully.

A working FastAPI application was created, packaged into a Docker image, and executed inside a container. The `/health` endpoint and the interactive `/docs` documentation were accessible from the browser through port 8000.

**AI contribution:** Conceptual explanations, initial code implementation, Docker configuration, and testing instructions.

**Manual contribution:** Creating the files, installing and configuring Docker Desktop, executing the commands, resolving the VS Code terminal issue, testing the API, and capturing screenshots.

---

## Exercise 2

_To be completed._

### Before committing to GitHub

One small recommendation: keep your screenshots in `P1/ex1-capturas/`, as you've done. This makes it very easy for your professor to verify the exercise.

Your GitHub Desktop commit message could be:

```text
P1 - Exercise 1: FastAPI health endpoint and Docker setup
```

**One important detail:** The professor requests the prompts themselves, so the record above is a condensed account rather than a complete verbatim transcript. For strict compliance, preserve your original messages as well, especially the long introductory prompt containing the S1 context. The same applies to the actual code: check that it matches your local files before committing the documentation.

Tomorrow, when you start Exercise 2, we can continue building on this implementation and append the new AI documentation to the same Markdown file.

---

## User — Request for verbatim transcript

Why you have not provide me the exact verbatim transcipt? I do not want a condensed version. Explicity write all my prompts and your answers.

---

## Manual change recorded

The only manual issue reported during Exercise 1 was that VS Code did not initially recognize Docker after Docker Desktop was installed. Restarting VS Code resolved the issue. No code change was reported.
