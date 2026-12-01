# syntax=docker/dockerfile:1
#
# IRENE (it4lia/irene, FBK), the learned nowcast of the ARCO Data Hub, served
# over HTTP for dpc_radar.irene. The code is the Hugging Face repo's, pinned to
# a commit; the weights are NOT in the image: `irene-weights` downloads them
# (compose.yaml) and they are mounted here read-only.
#
# It is the authors' Dockerfile with two differences:
# - gcc and libmagic to compile pysteps, which has no aarch64 wheel for
#   Python 3.13 (an Apple Silicon Mac or an ARM server would not build it);
# - uvicorn is started from the venv, not with `uv run`, which at start
#   syncs the development dependencies too.

ARG IRENE_COMMIT=6a37e54cebe0b5bb876490e88d4facc13197666e

FROM alpine/git:2.47.2 AS source
ARG IRENE_COMMIT
# Without git-lfs the large files stay pointers of a few bytes: the weights
# do not even get here.
RUN git init -q /src && cd /src \
    && git remote add origin https://huggingface.co/it4lia/irene \
    && git fetch -q --depth 1 origin "${IRENE_COMMIT}" \
    && git checkout -q FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${IRENE_COMMIT}"

FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv

COPY --from=source /src/pyproject.toml /src/uv.lock ./
RUN uv sync --locked --extra serve --no-dev --no-install-project
COPY --from=source /src/convgru_ensemble/ ./convgru_ensemble/
RUN uv sync --locked --extra serve --no-dev

ENV MODEL_CHECKPOINT=/weights/model.ckpt \
    DEVICE=cpu

RUN useradd --system --no-create-home irene
USER irene

EXPOSE 8000
ENTRYPOINT ["/app/.venv/bin/uvicorn", "convgru_ensemble.serve:app", "--host", "0.0.0.0", "--port", "8000"]
