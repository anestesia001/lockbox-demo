import os
import logging

import psycopg2
from flask import Flask, request, jsonify

from lockbox import get_secret


logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

SECRET_ID = os.environ["SECRET_ID"]

config = get_secret(SECRET_ID)

logging.info("Database configuration loaded")


def get_connection():
    return psycopg2.connect(
        host=config["DB_HOST"],
        port=config["DB_PORT"],
        dbname=config["DB_NAME"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        connect_timeout=5
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/ready")
def ready():
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")

        conn.close()

        return jsonify({"status": "ready"})

    except psycopg2.Error:
        return jsonify({
            "status": "not ready"
        }), 503


@app.get("/notes")
def get_notes():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id, content, created_at
                FROM notes
                ORDER BY id
            """)

            rows = cursor.fetchall()

        return jsonify([
            {
                "id": row[0],
                "content": row[1],
                "created_at": row[2].isoformat()
            }
            for row in rows
        ])

    finally:
        conn.close()


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True) or {}

    content = data.get("content")

    if not isinstance(content, str) or not content.strip():
        return jsonify({
            "error": "content is required"
        }), 400

    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO notes (content)
                VALUES (%s)
                RETURNING id
                """,
                (content,)
            )

            note_id = cursor.fetchone()[0]

        conn.commit()

        return jsonify({
            "id": note_id,
            "content": content
        }), 201

    finally:
        conn.close()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=8000
    )
