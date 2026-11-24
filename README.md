# Cloud Computing Homework 2

Mobina Kavusi · 40231046 · Fall 1405

This repository contains Docker layer experiments, a file-backed lab queue, a Redis
and Prometheus deployment, and the GitHub Actions workflows for releasing the queue.

## Docker image experiments

Prerequisites are Docker Engine, Docker Compose, Git, and Python 3.12.

```sh
cd part1
docker build --progress=plain -f Dockerfile.full -t cc-hello:full .
docker build --progress=plain -f Dockerfile.slim -t cc-hello:slim .
docker run --rm cc-hello:full
docker run --rm cc-hello:slim
docker image ls cc-hello
docker run --rm ghcr.io/mobinaamk/cc-hello:slim
```

For the cache experiment, build twice with each of `Dockerfile.full` and
`Dockerfile`, changing only a comment in `app.py` between builds. Compare the
`RUN pip install` step in the second build of each pair.

For the exercise with Docker secrets, run these commands in `part1/secrets`.
Use a made-up value and keep the generated image archives local.

```sh
printf 'HW2_DEMO_VALUE_40231046\n' > secret.txt
docker build -f Dockerfile.leaky -t secret-leaky .
docker build --no-cache -f Dockerfile.secret --secret id=demo,src=secret.txt -t secret-safe .
docker run --rm secret-leaky
docker run --rm secret-safe
docker save -o leaky.tar secret-leaky
docker save -o safe.tar secret-safe
```

## Queue and releases

See [the queue instructions](part2/README.md) for the standalone service,
three replicas, historical baseline, tests, Redis, metrics, and cleanup.

The CI workflow runs lint and tests in parallel, then builds an image. Successful
pushes to `main` create an annotated version tag, publish the built image to
`ghcr.io/mobinaamk/lab-queue`, then deploy the matching static page to GitHub Pages.

To restore an older page, open Actions → Deploy historical queue page,
choose the default branch for the workflow file, and enter the existing release
tag. The job checks out that tag and substitutes the version in the copy it publishes.

Pages project address: https://mobinaamk.github.io/cloud-computing-hw2/
