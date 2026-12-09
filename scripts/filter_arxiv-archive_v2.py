import json
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path


# ============================================================
# SETTINGS
# ============================================================

# Путь к скачанному 4-GB snapshot метаданных arXiv (JSON Lines);
# пути здесь и ниже — относительно текущей папки.
INPUT_FILE = Path("arxiv-archive/arxiv-metadata-oai-snapshot.json")

# Куда складывать результаты.
OUTPUT_DIR = Path("arxiv_filtered/cond-mat_2018-2024")

# Интервал дат ВКЛЮЧИТЕЛЬНО.
START_DATE = date(2018, 1, 1)
END_DATE = date(2024, 12, 31)

# Сколько записей в одном выходном файле.
CHUNK_SIZE = 1000

# Постфиксы файлов: есть doi или journal-ref -> точно опубликована,
# иначе -- неизвестно.
PUBLISHED_TAG = "published"
UNKNOWN_TAG = "maybeunpublished"

# Нужные категории.
CATEGORIES = [
    "cond-mat.dis-nn",
    "cond-mat.stat-mech",
    "cond-mat.str-el",
    "cond-mat.supr-con",
]


# ============================================================
# HELPERS
# ============================================================

def clean_text(text):
    """Collapse line breaks and repeated whitespace."""
    if not text:
        return ""
    return " ".join(text.split())


def get_first_submission_date(record):
    """
    Get the date of arXiv v1.

    Typical snapshot structure:

        "versions": [
            {
                "version": "v1",
                "created": "Mon, 2 Apr 2007 19:18:42 GMT"
            },
            ...
        ]

    Returns datetime.date or None.
    """

    versions = record.get("versions") or []

    if not versions:
        return None

    # Normally the first element is v1, but search explicitly
    # so that we do not rely unnecessarily on ordering.
    v1 = None

    for version in versions:
        if version.get("version") == "v1":
            v1 = version
            break

    if v1 is None:
        v1 = versions[0]

    created = v1.get("created")

    if not created:
        return None

    try:
        return parsedate_to_datetime(created).date()
    except (TypeError, ValueError, OverflowError):
        return None


def is_known_published(record):
    """
    Preliminary publication check: True if the snapshot has a
    non-empty "doi" or "journal-ref". False means "unknown", not
    "unpublished" -- these fields are often never filled in.
    """

    for field in ("doi", "journal-ref"):
        value = record.get(field)
        if value and str(value).strip():
            return True

    return False


class ChunkedWriter:
    """
    Writes JSONL lines into numbered files of at most CHUNK_SIZE
    lines each:

        <prefix>_001_<tag>.jsonl, <prefix>_002_<tag>.jsonl, ...

    Files are opened lazily, so no empty files are created.
    """

    def __init__(self, directory, prefix, tag, chunk_size):
        self.directory = directory
        self.prefix = prefix
        self.tag = tag
        self.chunk_size = chunk_size

        self.file = None
        self.part = 0
        self.in_current = 0
        self.total = 0

    def write(self, line):
        if self.file is None or self.in_current >= self.chunk_size:
            self._next_file()

        self.file.write(line)
        self.in_current += 1
        self.total += 1

    def _next_file(self):
        self.close()
        self.part += 1
        self.in_current = 0

        path = (
            self.directory
            / f"{self.prefix}_{self.part:03d}_{self.tag}.jsonl"
        )

        self.file = path.open("w", encoding="utf-8")

    def close(self):
        if self.file is not None:
            self.file.close()
            self.file = None


def make_output_record(record, submission_date):
    """
    Keep the metadata useful for subsequent analysis rather than
    copying every field from the original snapshot.
    """

    arxiv_id = record.get("id", "")

    categories = record.get("categories", "").split()

    return {
        "arxiv_id": arxiv_id,
        "url": f"https://arxiv.org/abs/{arxiv_id}",

        "title": clean_text(record.get("title", "")),
        "abstract": clean_text(record.get("abstract", "")),
        "authors": clean_text(record.get("authors", "")),

        "categories": categories,

        "submission_date": submission_date.isoformat(),
        "update_date": record.get("update_date"),

        "doi": record.get("doi"),
        "journal_ref": record.get("journal-ref"),
        "known_published": is_known_published(record),
        "comments": clean_text(record.get("comments", "")),
        "license": record.get("license"),
    }


# ============================================================
# MAIN FILTER
# ============================================================

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Two chunked output streams for each category:
    # known published / publication status unknown.
    writers = {}

    try:
        for category in CATEGORIES:

            safe_name = category.replace(".", "_")
            prefix = f"{safe_name}_{START_DATE}_{END_DATE}"

            writers[category] = {
                True: ChunkedWriter(
                    OUTPUT_DIR, prefix, PUBLISHED_TAG, CHUNK_SIZE
                ),
                False: ChunkedWriter(
                    OUTPUT_DIR, prefix, UNKNOWN_TAG, CHUNK_SIZE
                ),
            }

        processed = 0
        in_date_range = 0

        print(f"Input: {INPUT_FILE}")
        print()
        print(f"Date range: {START_DATE} ... {END_DATE}")
        print()
        print("Categories:")

        for category in CATEGORIES:
            print(f"  {category}")

        print()
        print("Processing...")

        # IMPORTANT:
        # Read the huge snapshot ONE LINE AT A TIME.
        #
        # We never load the whole 4 GB file into RAM.
        with INPUT_FILE.open(
            "r",
            encoding="utf-8"
        ) as source:

            for line_number, line in enumerate(source, start=1):

                line = line.strip()

                if not line:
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

                # Progress indicator.
                if processed % 100_000 == 0:
                    print(
                        f"  processed: {processed:,} records"
                    )

                submission_date = get_first_submission_date(record)

                if submission_date is None:
                    continue

                # Date filter.
                if not (
                    START_DATE
                    <= submission_date
                    <= END_DATE
                ):
                    continue

                in_date_range += 1

                # "categories" in the arXiv snapshot is a
                # space-separated string.
                article_categories = set(
                    record.get("categories", "").split()
                )

                matching_categories = (
                    article_categories.intersection(CATEGORIES)
                )

                if not matching_categories:
                    continue

                output_record = make_output_record(
                    record,
                    submission_date
                )

                json_line = json.dumps(
                    output_record,
                    ensure_ascii=False
                ) + "\n"

                published = output_record["known_published"]

                # An article can be written to several output
                # files if it belongs to several selected categories.
                for category in matching_categories:
                    writers[category][published].write(json_line)

    finally:

        # Ensure files are closed even if something goes wrong.
        for pair in writers.values():
            for writer in pair.values():
                writer.close()

    print()
    print("=" * 70)
    print(f"Total records processed: {processed:,}")
    print(f"Records in date range:   {in_date_range:,}")
    print()
    print("Selected papers:")
    print(
        f"  {'category':25s} {PUBLISHED_TAG:>10s} "
        f"{UNKNOWN_TAG:>17s} {'files':>6s}"
    )

    for category in CATEGORIES:
        pub = writers[category][True]
        unk = writers[category][False]
        print(
            f"  {category:25s} "
            f"{pub.total:10,d} "
            f"{unk.total:17,d} "
            f"{pub.part + unk.part:6d}"
        )

    print()
    print(f"Output directory:")
    print(OUTPUT_DIR.resolve())
    print()
    print("Done.")


if __name__ == "__main__":
    main()