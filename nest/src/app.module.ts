import { Module } from "@nestjs/common";
import { TypeOrmModule } from "@nestjs/typeorm";
import { Note } from "./note.entity";
import { NotesController } from "./notes.controller";
import { SeedService } from "./seed.service";

@Module({
  imports: [
    TypeOrmModule.forRoot({
      type: "better-sqlite3",
      database: "notes.db",
      entities: [Note],
      synchronize: true,
    }),
    TypeOrmModule.forFeature([Note]),
  ],
  controllers: [NotesController],
  providers: [SeedService],
})
export class AppModule {}
