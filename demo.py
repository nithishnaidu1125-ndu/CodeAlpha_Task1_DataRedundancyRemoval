"""
Demo / test-drive for the Data Redundancy Removal System (Task 1).
Run:  python demo.py
"""

import os
from redundancy_system import Database, RedundancyChecker


def main():
    db_path = "cloud_data.db"
    if os.path.exists(db_path):
        os.remove(db_path)  # fresh run each time

    db = Database(db_path)
    checker = RedundancyChecker(db, key_field="email", similarity_threshold=0.9)

    incoming_records = [
        {"name": "Ravi Kumar", "email": "ravi@example.com", "city": "Salem"},
        {"name": "Ravi Kumar", "email": "ravi@example.com", "city": "Salem"},  # exact duplicate
        {"name": "Ravi Kumar", "email": "ravi.k@example.com", "city": "Salem"},  # false positive (diff email)
        {"name": "Anita Sharma", "email": "anita@example.com", "city": "Chennai"},  # unique
        {"name": "Anita  Sharma", "email": "anita@example.com", "city": "Chennai"},  # near-dup, same email -> dup
    ]

    print(f"{'#':<3}{'Status':<16}{'Score':<8}Message")
    print("-" * 80)
    for i, record in enumerate(incoming_records, start=1):
        result = checker.add_record(record)
        print(f"{i:<3}{result.status.value:<16}{result.similarity_score:<8.2f}{result.message}")

    print("\nFinal records stored in database:")
    for row in db.all_records():
        print(" ", row)

    db.close()


if __name__ == "__main__":
    main()
