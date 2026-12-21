import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module";

async function boot() {
  const app = await NestFactory.create(AppModule, { logger: false });
  await app.listen(8080, "0.0.0.0");
}

boot();
