FROM golang:1.23-bookworm AS build
WORKDIR /src
COPY go.mod .
RUN go mod download || true
COPY main.go .
RUN go mod tidy && CGO_ENABLED=1 go build -o /notes .

FROM debian:bookworm-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libsqlite3-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /notes /app/notes
EXPOSE 8080
CMD ["./notes"]
