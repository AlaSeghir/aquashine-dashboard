# =====================================================================
#  TEMPLATE for src/_users.py  (this .example file is safe to commit).
#
#  The real file `src/_users.py` is gitignored and holds the actual
#  password hashes. To create it on a fresh machine:
#    1. Copy this file to  src/_users.py
#    2. Run  python manage_users.py  to set each user's username/password.
#
#  Never put plaintext passwords here — only bcrypt hashes (set via the helper).
#  Roles: "salesperson" | "sales_manager" | "admin"  (controls permissions)
#  Title: free text shown in the sidebar (display only).
# =====================================================================

USERS = {
    "FurkanSönmez": {
        "name": "Furkan Sönmez",
        "password_hash": "<run manage_users.py to fill this>",
        "role": "salesperson",
        "title": "🔧 Proje & Teklif Mühendisi",
    },
    "CüneytKaya": {
        "name": "Cüneyt Kaya",
        "password_hash": "<run manage_users.py to fill this>",
        "role": "salesperson",
        "title": "📊 Proje Satış Yöneticisi",
    },
    "NursenaEkinci": {
        "name": "Nursena Ekinci",
        "password_hash": "<run manage_users.py to fill this>",
        "role": "salesperson",
        "title": "🔧 Teklif Mühendisi",
    },
    "GülayKaya": {
        "name": "Gülay Kaya",
        "password_hash": "<run manage_users.py to fill this>",
        "role": "sales_manager",
        "title": "📊 Ankara Bölge Satış Müdürü",
    },
    "GökşenÖzgümüş": {
        "name": "Gökşen Özgümüş",
        "password_hash": "<run manage_users.py to fill this>",
        "role": "admin",
        "title": "🏢 Genel Müdür",
    },
}
