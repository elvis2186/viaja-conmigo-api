import os

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


def configurar_database(app):
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "La variable DATABASE_URL no está configurada"
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)