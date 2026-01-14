# config.py
# projenin hafızasıdır - veritabanı bilgileri burada saklanır

# veritabanı bağlantı bilgileri - postgre docker üzerinden çalıştığı için bu bilgilere ihtiyacımız var
DB_CONFIG = {
    "host": "localhost",
    "database": "data-db",
    "user": "postgres",
    "password": "postgres",
    "port": "5432"
}