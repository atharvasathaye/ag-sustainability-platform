import csv
import os

def verify_row(row):
    """Return the list of rule failures for one raw record (empty means clean)."""
    reason = []
    if not (row.get('region') or '').strip():
        reason.append("Missing Critical Data Element: Region")
    try:
        head_count = int(row.get('head_count'))
        if head_count <= 0:
            reason.append("Invalid Integrity Check: Negative/Zero Head Count")
    except (TypeError, ValueError):  # blank, missing column or non-numeric
        reason.append("Invalid Integrity Check: Non-integer Head Count")
    return reason


def ingest_and_verify():
    print("Starting ingestion and data verification...")
    
    clean_records = []
    quarantined_records = []
    
    with open('data/raw/usda_nass_livestock.csv', 'r') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            reason = verify_row(row)
            is_valid = not reason
            if is_valid:
                clean_records.append(row)
            else:
                row['quarantine_reason'] = " | ".join(reason)
                quarantined_records.append(row)
                
    os.makedirs('data/processed', exist_ok=True)
    os.makedirs('data/quarantine', exist_ok=True)

    # Both files are always written, even when empty, so a rerun never
    # leaves an older file behind.
    with open('data/processed/clean_usda.csv', 'w', newline='') as f:
        out_writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        out_writer.writeheader()
        out_writer.writerows(clean_records)

    with open('data/quarantine/quarantined_usda.csv', 'w', newline='') as f:
        out_writer = csv.DictWriter(f, fieldnames=fieldnames + ['quarantine_reason'], lineterminator='\n')
        out_writer.writeheader()
        out_writer.writerows(quarantined_records)

    print(f"Ingestion complete. Clean records: {len(clean_records)}, Quarantined records: {len(quarantined_records)}")
    
if __name__ == "__main__":
    ingest_and_verify()
