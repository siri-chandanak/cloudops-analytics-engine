import hashlib
import json
import secrets


def main() -> None:
    clients = {
        "writer": ["ingest"],
        "analyst": ["analytics"],
        "analyst-secondary": ["analytics"],
    }

    configuration = {}

    for name, scopes in clients.items():
        api_key = secrets.token_urlsafe(32)

        digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()

        configuration[name] = {
            "sha256": digest,
            "scopes": scopes,
        }

        print(f"{name.upper()} API KEY:")
        print(api_key)
        print()

    print("Add the following line to your .env file:")
    print()

    print(f"CLOUDOPS_API_KEYS_JSON='{json.dumps(configuration)}'")


if __name__ == "__main__":
    main()
