FROM ubuntu:22.04
RUN apt-get update \
    && apt-get install -y --no-install-recommends libsqlite3-0 libpq5 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app /app/app
COPY native /app/native
RUN mkdir -p /app/database
ENV LD_LIBRARY_PATH=/app/native
EXPOSE 8080
CMD ["./app"]
