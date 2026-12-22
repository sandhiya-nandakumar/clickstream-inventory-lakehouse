# Apache Superset Configuration

Superset is optional and is not claimed operational until Docker services and a database connection are verified.

Use the PostgreSQL service from `docker-compose.yml` after installing Docker Desktop:

```powershell
docker compose --profile superset up -d postgres
```

Recommended SQLAlchemy URI:

```text
postgresql+psycopg2://lakehouse:lakehouse-change-me@localhost:5432/lakehouse
```

Populate PostgreSQL from Gold outputs before connecting Superset. No Superset dashboard is claimed until the service, connection, datasets, and charts are verified.
