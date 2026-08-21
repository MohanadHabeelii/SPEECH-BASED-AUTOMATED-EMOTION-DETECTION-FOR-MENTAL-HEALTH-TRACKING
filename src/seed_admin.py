#!/usr/bin/env python
"""
Very small seeder.

• Ensures all tables defined in SQLAlchemy models exist.
• DOES NOT create any default users (admin/doctor/etc.).
  If you want users, add them directly in the database
  or extend this script later.
--------------------------------------------------------------------
Usage
-----

$ python seed_admin.py      # just makes sure the schema exists
"""

from app import create_app, db


def main() -> None:
    app = create_app()

    with app.app_context():
        db.create_all()               # idempotent – safe to run many times
        print("✔  Database tables verified/created – nothing else to do.")


if __name__ == "__main__":            # pragma: no cover
    main()
