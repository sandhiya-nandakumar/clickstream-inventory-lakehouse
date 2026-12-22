from pathlib import Path

from src.iceberg_lakehouse import create_catalog


def test_local_catalog_keeps_existing_catalog_and_warehouse_paths(tmp_path):
    catalog = create_catalog(tmp_path, "local")

    assert catalog.properties["uri"] == f"sqlite:///{(tmp_path / 'iceberg.db').as_posix()}"
    assert catalog.properties["warehouse"] == (tmp_path / "warehouse").as_posix()
    assert not (tmp_path / "iceberg_minio.db").exists()
