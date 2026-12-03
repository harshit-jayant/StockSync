import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


STATE_KEYS = ("products", "materials", "orders", "expenses")
STATE_ROW_ID = 1


class CloudStoreError(RuntimeError):
    pass


class ConcurrentUpdateError(CloudStoreError):
    pass


def validate_state(state):
    if not isinstance(state, dict) or not all(
        isinstance(state.get(key), list) for key in STATE_KEYS
    ):
        raise RuntimeError("The saved inventory data has an invalid format.")
    return {key: state[key] for key in STATE_KEYS}


def _request(base_url, api_key, method, path, body=None, prefer=None):
    create_only_request = (
        method == "POST"
        and path == "app_state?on_conflict=id"
        and prefer == "resolution=ignore-duplicates,return=representation"
    )
    if method != "GET" and not create_only_request:
        raise CloudStoreError("Unsupported shared inventory request method.")
    headers = {
        "apikey": api_key,
        "Authorization": "Bearer {}".format(api_key),
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    request = Request(
        "{}/rest/v1/{}".format(base_url.rstrip("/"), path),
        data=None if body is None else json.dumps(body, allow_nan=False).encode("utf-8"),
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, timeout=15) as response:
            response_body = response.read()
    except HTTPError as error:
        raise CloudStoreError(
            "The shared inventory service returned HTTP {}. Check its setup and try again."
            .format(error.code)
        ) from error
    except URLError as error:
        raise CloudStoreError(
            "Could not reach the shared inventory service. Check the connection and try again."
        ) from error
    if not response_body:
        return None
    return json.loads(response_body.decode("utf-8"))


def read_cloud_state(base_url, api_key):
    rows = _request(
        base_url,
        api_key,
        "GET",
        "app_state?id=eq.{}&select=data,version".format(STATE_ROW_ID),
    )
    if not isinstance(rows, list):
        raise CloudStoreError("The shared inventory service returned an invalid response.")
    if not rows:
        return None
    row = rows[0]
    return validate_state(row.get("data")), int(row["version"])


def initialize_cloud_state(base_url, api_key, state):
    return _request(
        base_url,
        api_key,
        "POST",
        "app_state?on_conflict=id",
        {
            "id": STATE_ROW_ID,
            "version": 1,
            "data": validate_state(state),
        },
        prefer="resolution=ignore-duplicates,return=representation",
    )


def load_cloud_state(base_url, api_key, initial_state):
    result = read_cloud_state(base_url, api_key)
    if result is None:
        initialize_cloud_state(base_url, api_key, initial_state)
        result = read_cloud_state(base_url, api_key)
    if result is None:
        raise CloudStoreError("The shared inventory could not be initialized.")
    return result


def import_cloud_state(base_url, api_key, state):
    if read_cloud_state(base_url, api_key) is not None:
        raise CloudStoreError(
            "The shared inventory already contains data. Import stopped to avoid overwriting it."
        )
    inserted = initialize_cloud_state(base_url, api_key, state)
    if not inserted:
        raise CloudStoreError(
            "The shared inventory was initialized by another request. "
            "Import stopped without overwriting it."
        )
