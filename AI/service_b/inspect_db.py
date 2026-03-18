
import sys
import os

# Modify sys.path to include src
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, 'src'))

from data_pipeline.db_loader import DBLoader
from sqlalchemy import inspect

loader = DBLoader()
inspector = inspect(loader.engine)
tables = inspector.get_table_names()
print(f"Tables: {tables}")

for table in tables:
    if "watch" in table or "history" in table or "member" in table or "content" in table:
        print(f"\nSchema for {table}:")
        for col in inspector.get_columns(table):
            print(f"  - {col['name']} ({col['type']})")
