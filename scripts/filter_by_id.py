import json
import re
from pathlib import Path


# ============================================================
# SETTINGS
# ============================================================

# Большой исходный arXiv snapshot (JSON Lines);
# пути здесь и ниже — относительно текущей папки.
INPUT_FILE = Path("arxiv-archive/arxiv-metadata-oai-snapshot.json")

# Итоговый обычный JSON-файл.
OUTPUT_FILE = Path("selected_arxiv_str-el_papers.json")


# Просто вставляй сюда нужные arXiv ID через пробелы
# или с новой строки — форматирование не имеет значения.
ARXIV_IDS_TEXT = """
2301.00361 2301.00472 2301.00474
"""


# ============================================================
# HELPERS
# ============================================================

def normalize_arxiv_id(value):
    """
    Accepts, for example:

        2301.00546
        2301.00546v2
        arXiv:2301.00546
        https://arxiv.org/abs/2301.00546
        https://arxiv.org/abs/2301.00546v3

    and converts all of them to:

        2301.00546
    """

    value = value.strip()

    if not value:
        return ""

    value = value.removeprefix("arXiv:")

    if "/abs/" in value:
        value = value.rsplit("/abs/", 1)[-1]

    # Remove version suffix: v1, v2, ...
    value = re.sub(r"v\d+$", "", value)

    return value


def clean_text(text):
    """Make title/abstract easier to use downstream."""
    if not text:
        return ""
    return " ".join(text.split())


def prepare_record(record):
    """
    Keep all useful arXiv metadata in a convenient form.
    """

    arxiv_id = record.get("id", "")

    result = dict(record)

    # Add convenient URL.
    result["url"] = f"https://arxiv.org/abs/{arxiv_id}"

    # Normalize the main textual fields.
    if "title" in result:
        result["title"] = clean_text(result["title"])

    if "abstract" in result:
        result["abstract"] = clean_text(result["abstract"])

    if "comments" in result:
        result["comments"] = clean_text(result["comments"])

    return result


# ============================================================
# MAIN
# ============================================================

def main():

    # Split on any whitespace.
    raw_ids = ARXIV_IDS_TEXT.split()

    requested_ids = [
        normalize_arxiv_id(x)
        for x in raw_ids
        if normalize_arxiv_id(x)
    ]

    # Remove accidental duplicates while preserving input order.
    requested_ids = list(dict.fromkeys(requested_ids))

    wanted = set(requested_ids)

    found = {}

    print(f"Input snapshot:")
    print(INPUT_FILE)
    print()

    print(f"Requested arXiv IDs: {len(requested_ids):,}")
    print("Scanning snapshot...")
    print()

    processed = 0

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as source:

        for line_number, line in enumerate(source, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

            except json.JSONDecodeError as exc:
                print(
                    f"Warning: invalid JSON at line "
                    f"{line_number}: {exc}"
                )
                continue

            processed += 1

            arxiv_id = normalize_arxiv_id(
                record.get("id", "")
            )

            if arxiv_id in wanted:

                found[arxiv_id] = prepare_record(record)

                print(
                    f"  found {arxiv_id} "
                    f"({len(found)}/{len(wanted)})"
                )

                # Once every requested paper has been found,
                # there is no reason to read the rest of the
                # 4-GB snapshot.
                if len(found) == len(wanted):
                    print()
                    print("All requested papers found.")
                    break

            if processed % 250_000 == 0:
                print(
                    f"  scanned {processed:,} records; "
                    f"found {len(found):,}/{len(wanted):,}"
                )

    # Preserve exactly the order in which IDs were supplied.
    output_records = [
        found[arxiv_id]
        for arxiv_id in requested_ids
        if arxiv_id in found
    ]

    missing_ids = [
        arxiv_id
        for arxiv_id in requested_ids
        if arxiv_id not in found
    ]

    # Write a normal JSON array.
    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            output_records,
            f,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("=" * 70)
    print(f"Snapshot records scanned: {processed:,}")
    print(f"Requested:                {len(requested_ids):,}")
    print(f"Found:                    {len(output_records):,}")
    print(f"Missing:                  {len(missing_ids):,}")
    print()

    if missing_ids:
        print("IDs NOT FOUND:")
        for arxiv_id in missing_ids:
            print(f"  {arxiv_id}")
        print()

    print("Output:")
    print(OUTPUT_FILE.resolve())
    print()
    print("Done.")


if __name__ == "__main__":
    main()