package notes;

import javax.sql.DataSource;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.core.annotation.Order;

@SpringBootApplication
public class NotesApplication {
    public static void main(String[] args) {
        SpringApplication.run(NotesApplication.class, args);
    }

    @Bean
    @Order(1)
    CommandLineRunner tune(DataSource dataSource) {
        return args -> {
            try (var conn = dataSource.getConnection(); var st = conn.createStatement()) {
                st.execute("PRAGMA journal_mode=WAL");
                st.execute("PRAGMA synchronous=NORMAL");
                st.execute("PRAGMA busy_timeout=5000");
            }
        };
    }

    @Bean
    @Order(2)
    CommandLineRunner seed(NoteRepository notes) {
        return args -> {
            if (notes.count() > 0) {
                return;
            }
            for (int i = 1; i <= 50; i++) {
                Note row = new Note();
                row.title = "Note " + i;
                row.body = "Body " + i;
                notes.save(row);
            }
        };
    }
}
