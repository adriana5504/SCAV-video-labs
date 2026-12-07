# P1 AI prompt records

- [Pau's existing conversation record](PROMPTS-pau.md)
- [Adriana's existing prompt record](PROMPTS-adri.md)

The linked records are preserved as supplied. This index does not claim to
reconstruct omitted earlier conversations or code attachments.

## Exercise 9 - infrastructure review (2026-12-07)

### User prompt

> Now do exercise 9.
>
> **9) AI review: your infrastructure**
>
> - Give your Dockerfiles and compose file to an AI and ask for a review: image size, running as root, layer caching, secrets...
> - Measure your image size **before and after** (**`docker images`**)
> - **`AI_REVIEW.md`**: suggestion -> accepted / rejected -> **why**
>
> **Rejecting a bad suggestion with a good reason scores more than accepting everything.**
>
> Professor note: Same format as S1 exercise 10, now on infrastructure. Typical good catches: slim base images, .dockerignore, non-root user, copying requirements.txt before the code.
>
> Also explain what you have done.

### Context actually inspected by the AI

`P1/Dockerfile`, `P1/ffmpeg/Dockerfile`, `P1/docker-compose.yml`,
`P1/.dockerignore`, `P1/requirements.txt`, application and worker entry points,
the existing test suite, and S1's review format. The AI also checked current
Docker images, containers and volumes, and the official Docker documentation.
No additional user prompt or independent AI reviewer was invented.

### Decisions, verification and corrections

See [AI_REVIEW.md](AI_REVIEW.md) for accepted/rejected suggestions, measured
sizes and runtime verification. Changes made by the AI are identified there;
they must not be presented as student-written manual fixes. The students'
exercise 5 justification was not edited.

Student manual corrections after this review: none recorded. The measured
results were obtained by running the commands recorded in `AI_REVIEW.md`.
