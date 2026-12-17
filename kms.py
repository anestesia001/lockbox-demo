import os
import base64

import requests

from cloud_auth import get_iam_token


KEY_ID = os.environ["KMS_KEY_ID"]

KMS_URL = "https://kms.yandex/kms/v1/keys"

AAD = base64.b64encode(
    b"notes-app:v1"
).decode()


def kms_request(operation, payload):
    token = get_iam_token()

    response = requests.post(
        f"{KMS_URL}/{KEY_ID}:{operation}",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json=payload,
        timeout=10
    )

    response.raise_for_status()

    return response.json()


def encrypt(text):
    plaintext = base64.b64encode(
        text.encode("utf-8")
    ).decode()

    result = kms_request(
        "encrypt",
        {
            "plaintext": plaintext,
            "aadContext": AAD
        }
    )

    return result["ciphertext"]


def decrypt(ciphertext):
    result = kms_request(
        "decrypt",
        {
            "ciphertext": ciphertext,
            "aadContext": AAD
        }
    )

    return base64.b64decode(
        result["plaintext"]
    ).decode("utf-8")
