FROM rust:1.83-bookworm AS build
WORKDIR /src
COPY Cargo.toml .
COPY src ./src
RUN cargo generate-lockfile && cargo update -p hyper-util --precise 0.1.10 && cargo build --release --locked

FROM debian:bookworm-slim
WORKDIR /app
COPY --from=build /src/target/release/notes /app/notes
EXPOSE 8080
CMD ["./notes"]
