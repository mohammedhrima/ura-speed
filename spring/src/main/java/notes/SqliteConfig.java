package notes;

import com.zaxxer.hikari.HikariDataSource;
import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Statement;
import javax.sql.DataSource;
import org.springframework.boot.autoconfigure.jdbc.DataSourceProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class SqliteConfig {
    @Bean
    DataSource dataSource(DataSourceProperties properties) {
        HikariDataSource inner = properties.initializeDataSourceBuilder()
            .type(HikariDataSource.class)
            .build();
        return new TunedDataSource(inner);
    }

    static final class TunedDataSource extends HikariDataSource {
        private final HikariDataSource inner;

        TunedDataSource(HikariDataSource inner) {
            this.inner = inner;
        }

        @Override
        public Connection getConnection() throws SQLException {
            return tune(inner.getConnection());
        }

        @Override
        public Connection getConnection(String username, String password) throws SQLException {
            return tune(inner.getConnection(username, password));
        }

        @Override
        public void close() {
            inner.close();
        }

        private static Connection tune(Connection conn) throws SQLException {
            try (Statement st = conn.createStatement()) {
                st.execute("PRAGMA journal_mode=WAL");
                st.execute("PRAGMA synchronous=NORMAL");
                st.execute("PRAGMA busy_timeout=5000");
            }
            return conn;
        }
    }
}
