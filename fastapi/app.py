from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Integer, String, create_engine, event, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

DB = Path(__file__).with_name("notes.db")
engine = create_engine(
    f"sqlite:///{DB}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def tune_sqlite(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()



class Base(DeclarativeBase):
    pass


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(String, nullable=False)


class NoteIn(BaseModel):
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)


class NoteOut(BaseModel):
    id: int
    title: str
    body: str


def seed() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        count = session.scalar(select(func.count()).select_from(Note)) or 0
        if count > 0:
            return
        session.add_all(
            [Note(title=f"Note {i}", body=f"Body {i}") for i in range(1, 51)]
        )
        session.commit()


seed()
app = FastAPI(title="Notes")


@app.get("/api/health")
def health() -> dict:
    with Session(engine) as session:
        count = session.scalar(select(func.count()).select_from(Note)) or 0
    return {"status": "ok", "notes": count}


@app.get("/api/notes", response_model=list[NoteOut])
def list_notes() -> list[NoteOut]:
    with Session(engine) as session:
        rows = session.scalars(select(Note).order_by(Note.id)).all()
        return [NoteOut(id=row.id, title=row.title, body=row.body) for row in rows]


@app.get("/api/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int) -> NoteOut:
    with Session(engine) as session:
        row = session.get(Note, note_id)
        if row is None:
            raise HTTPException(status_code=404, detail="unknown note")
        return NoteOut(id=row.id, title=row.title, body=row.body)


@app.post("/api/notes", response_model=NoteOut, status_code=201)
def create_note(payload: NoteIn) -> NoteOut:
    with Session(engine) as session:
        row = Note(title=payload.title, body=payload.body)
        session.add(row)
        session.commit()
        session.refresh(row)
        return NoteOut(id=row.id, title=row.title, body=row.body)
