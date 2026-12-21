import { Injectable, OnModuleInit } from "@nestjs/common";
import { InjectRepository } from "@nestjs/typeorm";
import { Repository } from "typeorm";
import { Note } from "./note.entity";

@Injectable()
export class SeedService implements OnModuleInit {
  constructor(@InjectRepository(Note) private readonly notes: Repository<Note>) {}

  async onModuleInit() {
    await this.notes.query("PRAGMA journal_mode=WAL");
    await this.notes.query("PRAGMA synchronous=NORMAL");
    await this.notes.query("PRAGMA busy_timeout=5000");
    if ((await this.notes.count()) > 0) {
      return;
    }
    const rows = [];
    for (let i = 1; i <= 50; i += 1) {
      rows.push(this.notes.create({ title: `Note ${i}`, body: `Body ${i}` }));
    }
    await this.notes.save(rows);
  }
}
