"""
Manage Aquashine CRM logins — set a user's USERNAME and/or PASSWORD.

Passwords are stored only as bcrypt hashes in src/_users.py (never plaintext).
A person's display NAME and ROLE stay fixed: the name is what links them to
their deals in the database, so it must not change here.

USAGE:
    python manage_users.py

It lists the users, you pick one, then set a new username and/or password.
After changing anything: push src/_users.py to the server and restart Streamlit.
"""
import sys
import getpass
import bcrypt
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src._users import USERS  # noqa: E402

USERS_FILE = ROOT / "src" / "_users.py"

HEADER = (
    "# =====================================================================\n"
    "#  PRIVATE - user logins for the Aquashine CRM.  (gitignored - never commit)\n"
    "#  Passwords are stored ONLY as bcrypt hashes. Change logins with:\n"
    "#       python manage_users.py\n"
    '#  Roles: "salesperson" | "sales_manager" | "admin"\n'
    "# =====================================================================\n\n"
)


def write_users(users):
    lines = ["USERS = {"]
    for u, info in users.items():
        lines.append(f'    "{u}": {{')
        lines.append(f'        "name": {info["name"]!r},')
        lines.append(f'        "password_hash": "{info["password_hash"]}",')
        lines.append(f'        "role": "{info["role"]}",')
        if info.get("title"):
            lines.append(f'        "title": {info["title"]!r},')
        lines.append("    },")
    lines.append("}")
    USERS_FILE.write_text(HEADER + "\n".join(lines) + "\n", encoding="utf-8")


def main():
    items = list(USERS.items())
    print("\nCurrent users:")
    for i, (u, info) in enumerate(items, 1):
        print(f"  {i}. {info['name']:<22} username: {u:<14} role: {info['role']}")

    choice = input("\nPick a user to update (number): ").strip()
    if not choice.isdigit() or not (1 <= int(choice) <= len(items)):
        print("[!] Invalid choice — nothing changed.")
        sys.exit(1)
    old_user, info = items[int(choice) - 1]
    print(f"\nUpdating: {info['name']}  (current username: {old_user})")

    # --- new username (optional) ---
    new_user = input(f"New username (press Enter to keep '{old_user}'): ").strip()
    if not new_user:
        new_user = old_user
    elif any(c.isspace() for c in new_user):
        print("[!] Username can't contain spaces — nothing changed.")
        sys.exit(1)
    elif new_user != old_user and new_user in USERS:
        print(f"[!] Username '{new_user}' is already taken — nothing changed.")
        sys.exit(1)

    # --- new password (optional) ---
    new_hash = info["password_hash"]
    p1 = getpass.getpass("New password (press Enter to keep current): ")
    if p1.strip():
        p2 = getpass.getpass("Confirm password: ")
        if p1 != p2:
            print("[!] Passwords do not match — nothing changed.")
            sys.exit(1)
        new_hash = bcrypt.hashpw(p1.encode("utf-8"), bcrypt.gensalt(12)).decode("utf-8")

    pw_changed = new_hash != info["password_hash"]
    if new_user == old_user and not pw_changed:
        print("Nothing changed.")
        sys.exit(0)

    # rebuild preserving order, renaming the key if needed
    new_users = {}
    for u, v in USERS.items():
        if u == old_user:
            v = dict(v)
            v["password_hash"] = new_hash
            new_users[new_user] = v
        else:
            new_users[u] = v
    write_users(new_users)

    changes = []
    if new_user != old_user:
        changes.append(f"username -> '{new_user}'")
    if pw_changed:
        changes.append("password changed")
    print(f"\n[OK] Updated {info['name']}: " + ", ".join(changes) + ".")
    print("Next, to make it live:")
    print("  1. Push src/_users.py to the server.")
    print("  2. Restart Streamlit on the server.")


if __name__ == "__main__":
    main()
