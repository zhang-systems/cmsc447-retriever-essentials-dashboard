"""
Replace campus IDs with anonymous Student_Keys before uploading to the dashboard.

Every unit must use the SAME secret salt, so the same student gets the same key in
every unit's file. That is what lets the dashboard count unique students and
students served by more than one unit, without ever seeing who they are.

Usage:
  python tools/make_student_key.py input.csv output.csv --id-column "Campus ID" --salt-file salt.txt

- input.csv must have the campus ID column plus Unit, Date, Activity_Type.
- The campus ID column is removed from output.csv and replaced by Student_Key.
- Keep salt.txt private (share it only with unit staff who prepare uploads). Never commit it.
"""
import argparse, csv, hashlib, hmac, sys


def student_key(campus_id: str, salt: bytes) -> str:
    digest = hmac.new(salt, campus_id.strip().upper().encode(), hashlib.sha256).hexdigest()
    return "S" + digest[:8]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--id-column", default="Campus ID")
    p.add_argument("--salt-file", required=True)
    a = p.parse_args()
    salt = open(a.salt_file, "rb").read().strip()
    if len(salt) < 16:
        sys.exit("Salt must be at least 16 characters.")
    with open(a.input, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or a.id_column not in rows[0]:
        sys.exit(f'Column "{a.id_column}" not found.')
    keep = [c for c in rows[0] if c != a.id_column]
    with open(a.output, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Student_Key"] + keep)
        for r in rows:
            w.writerow([student_key(r[a.id_column], salt)] + [r[c] for c in keep])
    print(f"Wrote {len(rows)} rows to {a.output}")


if __name__ == "__main__":
    main()
