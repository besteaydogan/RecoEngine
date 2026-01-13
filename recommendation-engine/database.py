<<<<<<< HEAD
# database.py - PG8000 versiyonu
import pg8000
from contextlib import contextmanager
from config import settings

class Database:
    @contextmanager
    def get_connection(self):
        conn = pg8000.connect(
            host=settings.DB_HOST,
            port=int(settings.DB_PORT),
            database=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        try:
            yield conn
        finally:
            conn.close()
    
    @contextmanager
    def get_cursor(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                yield cursor
                conn.commit()
            except:
                conn.rollback()
                raise
            finally:
                cursor.close()

=======
# database.py - PG8000 versiyonu
import pg8000
from contextlib import contextmanager
from config import settings

class Database:
    @contextmanager
    def get_connection(self):
        conn = pg8000.connect(
            host=settings.DB_HOST,
            port=int(settings.DB_PORT),
            database=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        try:
            yield conn
        finally:
            conn.close()
    
    @contextmanager
    def get_cursor(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                yield cursor
                conn.commit()
            except:
                conn.rollback()
                raise
            finally:
                cursor.close()

>>>>>>> feature-kafka
db = Database()