import {
  Body,
  Controller,
  Get,
  HttpCode,
  NotFoundException,
  Param,
  Post,
  UnprocessableEntityException,
} from "@nestjs/common";
import { InjectRepository } from "@nestjs/typeorm";
import { Repository } from "typeorm";
import { Note } from "./note.entity";

@Controller("api")
export class NotesController {
  constructor(@InjectRepository(Note) private readonly notes: Repository<Note>) {}

  @Get("health")
  async health() {
    return { status: "ok", notes: await this.notes.count() };
  }

  @Get("notes")
  list() {
    return this.notes.find({ order: { id: "ASC" } });
  }

  @Get("notes/:id")
  async get(@Param("id") id: string) {
    const row = await this.notes.findOne({ where: { id: Number(id) } });
    if (!row) {
      throw new NotFoundException("unknown note");
    }
    return row;
  }

  @Post("notes")
  @HttpCode(201)
  async create(@Body() payload: { title?: string; body?: string }) {
    if (!payload?.title || !payload?.body) {
      throw new UnprocessableEntityException("title and body required");
    }
    const row = this.notes.create({ title: payload.title, body: payload.body });
    return this.notes.save(row);
  }
}
