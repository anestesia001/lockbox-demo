import requests

from cloud_auth import get_iam_token


LOCKBOX_URL = (
    "https://payload.lockbox.api.cloud.yandex.net"
    "/lockbox/v1/secrets"
)


def get_secret(secret_id):
    token = get_iam_token()

    response = requests.get(
        f"{LOCKBOX_URL}/{secret_id}/payload",
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=10
    )

    response.raise_for_status()

    payload = response.json()

    return {
        entry["key"]: entry["textValue"]
        for entry in payload["entries"]
    }
