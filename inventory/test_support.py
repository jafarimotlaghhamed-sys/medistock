"""Restore a pristine test database after committed cross-connection tests."""
import sqlite3

from django.db import connection
from django.test import TransactionTestCase


class SnapshotTransactionTestCase(TransactionTestCase):
    @classmethod
    def _fixture_setup(cls):
        super()._fixture_setup()
        connection.ensure_connection()
        cls.snapshot = sqlite3.connect(":memory:")
        connection.connection.backup(cls.snapshot)

    def _fixture_teardown(self):
        # A normal flush correctly fails on immutable ledger rows. Restore the
        # whole disposable file via SQLite's backup API after workers close.
        connection.ensure_connection()
        try:
            self.snapshot.backup(connection.connection)
        finally:
            self.snapshot.close()
