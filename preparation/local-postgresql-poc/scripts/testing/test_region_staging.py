
"""Integration test: load region.tbl into PostgreSQL staging."""

from pathlib import Path
from uuid import UUID

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.stage_loader import stage_table


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONTRACT_PATH = PROJECT_ROOT / "contracts" / "tables" / "region.yaml"

SOURCE_FILE = Path(
    r"F:\data_engineering\data_set\tpch\test_sf001\region.tbl"
)

MIGRATION_RUN_ID = UUID(
    "5623d390-029c-42f6-a3b1-8f86b61f2963"
)


def main() -> None:
    contract = load_contract(CONTRACT_PATH)

    with get_connection() as connection:
        records_loaded = stage_table(
            connection=connection,
            contract=contract,
            source_file=SOURCE_FILE,
            migration_run_id=MIGRATION_RUN_ID,
        )

    print(f"Records staged successfully: {records_loaded}")


if __name__ == "__main__":
    main()
