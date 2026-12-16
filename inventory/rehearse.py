"""Run with python -m inventory.rehearse PATH_TO_OFFLINE_SYNTHETIC_V1."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import django
from django.conf import settings
from django.core.management import call_command
from django.db import connections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "medistock_web.settings")
    with TemporaryDirectory(prefix="medistock-rehearsal-") as directory:
        settings.DATABASES["default"]["NAME"] = Path(directory) / "destination.sqlite3"
        django.setup()
        from .legacy_import import import_synthetic_fixture
        from .models import Batch, CatalogItem, StockMovement

        try:
            call_command("migrate", interactive=False, verbosity=0)
            receipt = import_synthetic_fixture(args.fixture)
            print(f"Verified {CatalogItem.objects.count()} items, {Batch.objects.count()} batches, "
                  f"{StockMovement.objects.count()} movements. Source SHA-256 {receipt.source_digest}")
        finally:
            connections.close_all()


if __name__ == "__main__":
    main()
