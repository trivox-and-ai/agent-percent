# The game and its engine, from Debian's own packages. Used without network and as an ordinary user.
FROM debian:trixie-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends dsda-doom freedoom python3 \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home player
USER player
WORKDIR /tmp
