# backend/services/schema_discovery.py
from sqlalchemy import create_engine, inspect

class SchemaDiscovery:
    def analyze_database(self, connection_string: str) -> dict:
        try:
            engine = create_engine(connection_string)
            inspector = inspect(engine)

            schema_details = {}
            table_names = inspector.get_table_names()

            for table_name in table_names:
                columns = []
                # inspector.get_columns() returns a list of dictionaries with column info
                for column in inspector.get_columns(table_name):
                    columns.append({
                        "name": column['name'],
                        "type": str(column['type']) # Convert the type object to a readable string
                    })
                schema_details[table_name] = columns

            # The returned JSON will now have a nested structure
            return {"status": "success", "schema": schema_details}
        except Exception as e:
            return {"status": "error", "message": str(e)}