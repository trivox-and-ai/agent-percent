# The lab of the runner, from Debian's own packages in fixed versions. Used without network and as an ordinary user.
FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
RUN apt-get update \
 && apt-get install -y --no-install-recommends dsda-doom=0.29.0+dfsg-1 freedoom=0.13.0-2 python3=3.13.5-1 \
    xvfb=2:21.1.16-1.3+deb13u4 x11-utils=7.7+7 ffmpeg=7:7.1.6-0+deb13u1 \
 && rm -rf /var/lib/apt/lists/*
COPY *.py /lab/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /tmp
CMD ["python3", "/lab/lab.py"]
