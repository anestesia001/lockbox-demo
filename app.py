import os
import logging

import requests
import psycopg2

from flask import Flask, request, jsonify

from secret_cache import SecretCache
from kms import encrypt, decrypt


logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

secret_cache = SecretCache(
    secret_id=os.environ["SECRET_ID"],
    ttl=60
)


def get_connection():
    config = secret_cache.get()

    return psycopg2.connect(
        host=config["DB_HOST"],
        port=config["DB_PORT"],
        dbname=config["DB_NAME"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        connect_timeout=5
    )


@app.errorhandler(requests.RequestException)
def cloud_api_error(error):
    logging.error("Cloud API request failed")

    return jsonify({
        "error": "Cloud service unavailable"
    }), 503


@app.errorhandler(psycopg2.Error)
def database_error(error):
    logging.error("Database operation failed")

    return jsonify({
        "error": "Database unavailable"
    }), 503


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/ready")
def ready():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")

        return jsonify({"status": "ready"})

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

    if len(content.encode("utf-8")) > 8192:
        return jsonify({
            "error": "note is too large"
        }), 400

    ciphertext = encrypt(content)

    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO secure_notes (ciphertext)
                VALUES (%s)
                RETURNING id
                """,
                (ciphertext,)
            )

            note_id = cursor.fetchone()[0]

        conn.commit()

        return jsonify({
            "id": note_id,
            "status": "created"
        }), 201

    finally:
        conn.close()


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ciphertext
                FROM secure_notes
                WHERE id = %s
                """,
                (note_id,)
            )

            row = cursor.fetchone()

    finally:
        conn.close()

    if row is None:
        return jsonify({
            "error": "Note not found"
        }), 404

    content = decrypt(row[0])

    return jsonify({
        "id": note_id,
        "content": content
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=8000
    )
