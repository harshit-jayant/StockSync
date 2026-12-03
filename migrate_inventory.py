import argparse
import json
from pathlib import Path

from cloud_services import CloudStoreError, import_cloud_state, validate_state
from deployment_config import (
    DeploymentConfigurationError,
    ensure_local_data_import_allowed,
    load_runtime_configuration,
)


ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "backend" / "inventory_data.json"


def main():
    parser = argparse.ArgumentParser(
        description="Import the local inventory JSON into an empty Supabase table."
    )
    parser.add_argument(
        "--confirm-cloud-upload",
        action="store_true",
        help="Confirm that the local inventory may be copied to the configured cloud database.",
    )
    args = parser.parse_args()
    if not args.confirm_cloud_upload:
        parser.error(
            "This command uploads inventory data. Review the destination and rerun "
            "with --confirm-cloud-upload only when ready."
        )

    try:
        configuration = load_runtime_configuration()
        ensure_local_data_import_allowed(configuration)
    except DeploymentConfigurationError as error:
        parser.error(str(error))
    if configuration.mode != "cloud":
        parser.error("Set STOCKSYNC_APP_MODE=cloud or [app].mode = 'cloud'.")
    url = configuration.supabase_url
    api_key = configuration.service_role_key
    if not url or not api_key:
        parser.error("Configure the Supabase URL and service-role key server-side.")
    if not DATA_FILE.exists():
        parser.error("No local inventory JSON file was found at {}.".format(DATA_FILE))

    with DATA_FILE.open("r", encoding="utf-8") as data_file:
        state = validate_state(json.load(data_file))
    try:
        import_cloud_state(url, api_key, state)
    except CloudStoreError as error:
        parser.error(str(error))
    print("Inventory copied to the empty cloud table.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
