import builtins, sys
builtins.input = lambda *a, **kw: 'YES'
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')

from sqlalchemy import text
from src.database import get_engine

engine = get_engine()
with engine.begin() as conn:
    conn.execute(text("TRUNCATE TABLE deals RESTART IDENTITY"))
print("[OK] Deals table truncated, ID sequence reset")

for person in ['Furkan Sönmez', 'Cüneyt Kaya', 'Nursena Ekinci', 'Gülay Kaya']:
    print(f"\n{'='*50}")
    print(f"Migrating: {person}")
    sys.argv = ['migrate_excel_to_db.py', '--person', person, '--commit', '--force']
    exec(open('migrate_excel_to_db.py', encoding='utf-8').read())
