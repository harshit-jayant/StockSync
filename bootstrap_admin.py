import argparse
from getpass import getpass

from auth_service import (
    AuthDatabaseError,
    AuthenticationError,
    create_initial_admin,
    migrate_auth_schema,
)
from deployment_config import DeploymentConfigurationError


def main():
    parser = argparse.ArgumentParser(
        description="Create the first StockSync administrator securely."
    )
    parser.add_argument("--name", required=True, help="Administrator's full name")
    parser.add_argument("--email", required=True, help="Administrator's email address")
    args = parser.parse_args()

    try:
        migrate_auth_schema()
    except DeploymentConfigurationError as error:
        parser.error(str(error))
    except AuthDatabaseError as error:
        parser.error(str(error))
    password = getpass("Choose an administrator password: ")
    confirmation = getpass("Confirm administrator password: ")
    if password != confirmation:
        parser.error("Passwords do not match.")
    try:
        user = create_initial_admin(args.name, args.email, password)
    except (AuthenticationError, AuthDatabaseError) as error:
        parser.error(str(error))
    print("Created initial administrator account for {}.".format(user["email"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
