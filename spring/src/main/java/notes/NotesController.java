package notes;

import java.util.Map;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
public class NotesController {
    private final NoteRepository notes;

    public NotesController(NoteRepository notes) {
        this.notes = notes;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of("status", "ok", "notes", notes.count());
    }

    @GetMapping("/notes")
    public Iterable<Note> list() {
        return notes.findAll(Sort.by("id"));
    }

    @GetMapping("/notes/{id}")
    public Note get(@PathVariable int id) {
        return notes.findById(id).orElseThrow(
            () -> new ResponseStatusException(HttpStatus.NOT_FOUND, "unknown note")
        );
    }

    @PostMapping("/notes")
    @ResponseStatus(HttpStatus.CREATED)
    public Note create(@RequestBody NoteIn payload) {
        if (payload.title == null || payload.title.isBlank()
            || payload.body == null || payload.body.isBlank()) {
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY, "title and body required");
        }
        Note row = new Note();
        row.title = payload.title;
        row.body = payload.body;
        return notes.save(row);
    }
}
