import requests


METADATA_URL = (
    "http://169.254.169.254"
    "/computeMetadata/v1/instance/"
    "service-accounts/default/token"
)


def get_iam_token():
    response = requests.get(
        METADATA_URL,
        headers={
            "Metadata-Flavor": "Google"
        },
        timeout=5
    )

    response.raise_for_status()

    return response.json()["access_token"]
