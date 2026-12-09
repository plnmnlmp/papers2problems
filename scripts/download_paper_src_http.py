"""
Per-paper arXiv source downloader over HTTP (export.arxiv.org).

Replaces the S3 bulk-chunk route of download_paper_src.py: one request per
paper to https://export.arxiv.org/src/<id> (a few MB) instead of a ~500 MB
S3 chunk per paper. The extraction part (largest .tex from the package,
PDF / zip / single-gzip fallbacks) is copied unchanged from
download_paper_src.py, so output file names are the same:
    <arxiv_id>_<original tex name>

Politeness (arXiv terms of use / robots page):
  - export.arxiv.org, not arxiv.org (robots.txt there disallows /src, /e-print);
  - one connection, at least MIN_INTERVAL seconds between request starts;
  - honest User-Agent (fill CONTACT_EMAIL to add a mailto);
  - 429/5xx: wait (Retry-After if given) and retry; a 429 also doubles
    the interval between requests for the rest of the run;
  - a body shorter than Content-Length is retried as a network error;
  - 403: pause; a second 403 in a row stops the whole run, because arXiv
    treats continued requests after "403 Access denied" as an attack;
  - MAX_CONSECUTIVE_FAILURES download failures in a row also stop the run.

Papers that already have a file <arxiv_id>_* in the output directory are
skipped, so the script can be rerun after an interruption.

Usage:
    python download_paper_src_http.py [ids_file] [output_dir]
"""

import argparse
import datetime
import gzip
import http.client
import os
import re
import shutil
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

from pathlib import Path, PurePosixPath


# ============================================================
# SETTINGS
# ============================================================

# Defaults, relative to the current directory; both can be given on the
# command line. The ids file has one arXiv id per line (here: the tier-A
# list of the second abstract-screening pass).
DEFAULT_IDS_FILE = Path("arxiv_filtered/second_filter/pass2_tierA_all.txt")
DEFAULT_OUTPUT_DIR = Path("arxiv_filtered/second_filter/full_texts")

SRC_URL = "https://export.arxiv.org/src/{}"

# Seconds between the starts of two consecutive requests; doubled after
# each HTTP 429, up to MAX_INTERVAL.
MIN_INTERVAL = 3.0
MAX_INTERVAL = 24.0

TIMEOUT = 120
MAX_RETRIES = 3
MAX_CONSECUTIVE_FAILURES = 5

# Pause after a single 403 before trying the next paper.
FORBIDDEN_PAUSE = 120

# Optional: arXiv admins can contact you instead of blocking.
CONTACT_EMAIL = ""

USER_AGENT = "critpt-src-fetch/1.0 (per-paper source download for research)"

# Set in main(): the extraction functions below write into OUTPUT_DIR,
# which is a staging folder; finished files are then moved to the output dir.
OUTPUT_DIR = None


# ============================================================
# ID HANDLING
# ============================================================

ARXIV_ID_RE = re.compile(r"^\d{4}\.\d{4,5}$")


def normalize_id(value):
    value = value.strip()

    value = value.removeprefix("arXiv:")

    if "/abs/" in value:
        value = value.rsplit("/abs/", 1)[-1]

    # Remove v1, v2, ...
    value = re.sub(r"v\d+$", "", value)

    return value


def parse_ids(text):
    result = []

    for raw in text.split():
        arxiv_id = normalize_id(raw)

        if not ARXIV_ID_RE.match(arxiv_id):
            raise ValueError(
                f"Unsupported arXiv ID: {raw!r}. "
                "This script currently expects modern IDs like 2301.04170."
            )

        if arxiv_id not in result:
            result.append(arxiv_id)

    return result


# ============================================================
# WINDOWS-SAFE FILENAMES
# ============================================================

def safe_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = name.rstrip(". ")

    if not name:
        name = "source"

    return name


def output_name(arxiv_id, original_name):
    original_name = safe_filename(original_name)
    return f"{arxiv_id}_{original_name}"


# ============================================================
# HTTP DOWNLOAD
# ============================================================

class FetchError(Exception):

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class Stop(Exception):
    pass


_last_request = 0.0


def polite_wait():
    global _last_request

    delay = MIN_INTERVAL - (time.monotonic() - _last_request)

    if delay > 0:
        time.sleep(delay)

    _last_request = time.monotonic()


def user_agent():
    if CONTACT_EMAIL:
        return USER_AGENT[:-1] + f"; mailto:{CONTACT_EMAIL})"
    return USER_AGENT


def slow_down():
    """After a 429, double the interval between requests for the rest of the run."""
    global MIN_INTERVAL

    if MIN_INTERVAL < MAX_INTERVAL:
        MIN_INTERVAL = min(2 * MIN_INTERVAL, MAX_INTERVAL)
        print(f"    rate limited: interval raised to {MIN_INTERVAL:.0f} s", flush=True)


def retry_delay(headers, attempt, base=60):
    value = (headers.get("Retry-After", "") if headers else "").strip()

    if value.isdigit():
        return min(int(value), 900)

    return base * attempt


def fetch_package(arxiv_id, temp_dir):
    """
    Download the source package of one paper (latest version).

    Returns (path, served_filename). The bytes are saved as they come
    (no Content-Encoding decoding), so the package format is sniffed later
    by process_article_package exactly as for S3 packages.
    """

    url = SRC_URL.format(arxiv_id)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent()},
    )
    path = temp_dir / f"{arxiv_id}.pkg"

    for attempt in range(1, MAX_RETRIES + 1):

        polite_wait()

        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                served = response.headers.get_filename() or ""
                expected = response.headers.get("Content-Length")

                with path.open("wb") as out:
                    shutil.copyfileobj(response, out, 1 << 20)

                # http.client does not raise on a connection closed early
                # when reading in blocks, so check the length ourselves.
                size = path.stat().st_size

                if expected is not None and size != int(expected):
                    raise http.client.IncompleteRead(b"", int(expected) - size)

            return path, served

        except urllib.error.HTTPError as exc:

            if exc.code == 403:
                raise FetchError("HTTP 403 Forbidden", status=403)

            if exc.code == 404:
                raise FetchError("HTTP 404: no source package", status=404)

            if exc.code == 429:
                slow_down()

            if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                wait = retry_delay(exc.headers, attempt, base=300 if exc.code == 429 else 60)
                print(f"    HTTP {exc.code}, waiting {wait} s and retrying", flush=True)
                time.sleep(wait)
                continue

            raise FetchError(f"HTTP {exc.code}", status=exc.code)

        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:

            if attempt < MAX_RETRIES:
                wait = 30 * attempt
                print(f"    network error ({exc}), waiting {wait} s and retrying", flush=True)
                time.sleep(wait)
                continue

            raise FetchError(f"network error: {exc}")

    raise FetchError("retries exhausted")


# ============================================================
# SOURCE PACKAGE PROCESSING (unchanged from download_paper_src.py)
# ============================================================

def starts_with_pdf(path):
    with path.open("rb") as f:
        return f.read(5) == b"%PDF-"


def starts_with_gzip(path):
    with path.open("rb") as f:
        return f.read(2) == b"\x1f\x8b"


def looks_like_text(path):
    try:
        with path.open("rb") as f:
            sample = f.read(8192)

        if b"\x00" in sample:
            return False

        sample.decode("utf-8")
        return True

    except UnicodeDecodeError:
        try:
            sample.decode("latin-1")
            return True
        except UnicodeDecodeError:
            return False


def save_pdf(arxiv_id, source_path):
    name = output_name(
        arxiv_id,
        source_path.name
        if source_path.suffix.lower() == ".pdf"
        else "source.pdf",
    )

    destination = OUTPUT_DIR / name

    shutil.copyfile(source_path, destination)

    return destination


def largest_tex_from_tar(arxiv_id, package_path):
    """
    Open tar / tar.gz / tar.bz2 / tar.xz and extract the largest .tex.
    """

    with tarfile.open(package_path, "r:*") as archive:

        tex_members = [
            member
            for member in archive.getmembers()
            if member.isfile()
            and member.name.lower().endswith(".tex")
        ]

        if not tex_members:
            return None

        largest = max(
            tex_members,
            key=lambda member: member.size,
        )

        source = archive.extractfile(largest)

        if source is None:
            return None

        original_name = PurePosixPath(largest.name).name

        destination = OUTPUT_DIR / output_name(
            arxiv_id,
            original_name,
        )

        with destination.open("wb") as out:
            shutil.copyfileobj(source, out)

        print(
            f"    largest TeX: {largest.name} "
            f"({largest.size:,} bytes)"
        )

        return destination


def largest_tex_from_zip(arxiv_id, package_path):

    with zipfile.ZipFile(package_path) as archive:

        candidates = [
            item
            for item in archive.infolist()
            if not item.is_dir()
            and item.filename.lower().endswith(".tex")
        ]

        if not candidates:
            return None

        largest = max(
            candidates,
            key=lambda item: item.file_size,
        )

        original_name = PurePosixPath(
            largest.filename
        ).name

        destination = OUTPUT_DIR / output_name(
            arxiv_id,
            original_name,
        )

        with archive.open(largest) as source:
            with destination.open("wb") as out:
                shutil.copyfileobj(source, out)

        return destination


def process_gzipped_single_file(arxiv_id, package_path, temp_dir):
    """
    arXiv also has old/special source packages which are a gzip-compressed
    single file rather than a tar.gz.
    """

    decompressed = temp_dir / f"{arxiv_id}_decompressed"

    with gzip.open(package_path, "rb") as source:
        with decompressed.open("wb") as out:
            shutil.copyfileobj(source, out)

    # It could still turn out to contain a tar.
    try:
        result = largest_tex_from_tar(
            arxiv_id,
            decompressed,
        )

        if result is not None:
            return result

    except tarfile.ReadError:
        pass

    if starts_with_pdf(decompressed):
        return save_pdf(
            arxiv_id,
            decompressed,
        )

    if looks_like_text(decompressed):

        destination = OUTPUT_DIR / output_name(
            arxiv_id,
            "source.tex",
        )

        shutil.copyfile(
            decompressed,
            destination,
        )

        return destination

    return None


def process_article_package(arxiv_id, package_path, temp_dir):

    # --------------------------------------------------------
    # PDF-only submission
    # --------------------------------------------------------

    if starts_with_pdf(package_path):
        return save_pdf(
            arxiv_id,
            package_path,
        )

    # --------------------------------------------------------
    # tar / tar.gz / tar.xz / tar.bz2
    # --------------------------------------------------------

    try:
        result = largest_tex_from_tar(
            arxiv_id,
            package_path,
        )

        if result is not None:
            return result

        # Valid archive, but no .tex.
        raise RuntimeError(
            "Archive contains no .tex files"
        )

    except tarfile.ReadError:
        pass

    # --------------------------------------------------------
    # zip
    # --------------------------------------------------------

    if zipfile.is_zipfile(package_path):

        result = largest_tex_from_zip(
            arxiv_id,
            package_path,
        )

        if result is None:
            raise RuntimeError(
                "ZIP archive contains no .tex files"
            )

        return result

    # --------------------------------------------------------
    # gzip containing one file, not a tar
    # --------------------------------------------------------

    if starts_with_gzip(package_path):

        result = process_gzipped_single_file(
            arxiv_id,
            package_path,
            temp_dir,
        )

        if result is None:
            raise RuntimeError(
                "Unknown data inside gzip stream"
            )

        return result

    # --------------------------------------------------------
    # Plain TeX
    # --------------------------------------------------------

    if looks_like_text(package_path):

        destination = OUTPUT_DIR / output_name(
            arxiv_id,
            "source.tex",
        )

        shutil.copyfile(
            package_path,
            destination,
        )

        return destination

    raise RuntimeError(
        "Unknown source package format"
    )


# ============================================================
# RESUME SUPPORT
# ============================================================

def already_done(output_dir, arxiv_id):
    return any(
        output_dir.glob(f"{arxiv_id}_*")
    )


# ============================================================
# MAIN
# ============================================================

def main():
    global OUTPUT_DIR

    parser = argparse.ArgumentParser()
    parser.add_argument("ids_file", nargs="?", type=Path, default=DEFAULT_IDS_FILE)
    parser.add_argument("output_dir", nargs="?", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    ids = parse_ids(args.ids_file.read_text(encoding="utf-8"))
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # Extraction writes into a staging folder on the same volume; the
    # finished file is moved into output_dir in one step, so an interrupted
    # run never leaves a truncated <id>_*.tex that would be skipped later.
    staging = output_dir / "_staging"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    OUTPUT_DIR = staging

    pending = [
        arxiv_id
        for arxiv_id in ids
        if not already_done(output_dir, arxiv_id)
    ]

    print(f"Requested papers: {len(ids)}")
    print(f"Output directory: {output_dir}")
    print(f"Already present:  {len(ids) - len(pending)}")
    print(f"Still to process: {len(pending)}")
    print(flush=True)

    log_path = output_dir / "_download_log.tsv"
    new_log = not log_path.exists()
    log = log_path.open("a", encoding="utf-8")

    if new_log:
        log.write("utc_time\tarxiv_id\tstatus\tbytes\tserved_name\tresult\n")

    def log_row(arxiv_id, status, size, served, result):
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        log.write(f"{now}\t{arxiv_id}\t{status}\t{size}\t{served}\t{result}\n")
        log.flush()

    failures = {}
    downloaded_bytes = 0
    saved = 0
    consecutive_failures = 0
    consecutive_403 = 0
    stop_reason = None

    try:

        for number, arxiv_id in enumerate(pending, start=1):

            if already_done(output_dir, arxiv_id):
                continue

            print(f"[{number}/{len(pending)}] {arxiv_id}", flush=True)

            with tempfile.TemporaryDirectory() as tmp:

                temp_dir = Path(tmp)

                try:
                    package_path, served = fetch_package(arxiv_id, temp_dir)

                except FetchError as exc:

                    failures[arxiv_id] = str(exc)
                    log_row(arxiv_id, "fail", 0, "", str(exc))
                    print(f"    FAILED: {exc}", flush=True)

                    consecutive_failures += 1

                    if exc.status == 403:
                        consecutive_403 += 1

                        if consecutive_403 >= 2:
                            raise Stop("two 403 responses in a row: access denied, stopping")

                        print(f"    pausing {FORBIDDEN_PAUSE} s after 403", flush=True)
                        time.sleep(FORBIDDEN_PAUSE)

                    else:
                        consecutive_403 = 0

                    if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                        raise Stop(f"{consecutive_failures} download failures in a row, stopping")

                    continue

                consecutive_failures = 0
                consecutive_403 = 0

                size = package_path.stat().st_size
                downloaded_bytes += size
                print(f"    downloaded {served or '?'} ({size:,} bytes)", flush=True)

                try:
                    result = process_article_package(
                        arxiv_id,
                        package_path,
                        temp_dir,
                    )

                    final_path = output_dir / result.name
                    os.replace(result, final_path)
                    saved += 1

                    log_row(arxiv_id, "ok", size, served, final_path.name)
                    print(f"    -> {final_path.name}", flush=True)

                except Exception as exc:

                    reason = f"{type(exc).__name__}: {exc}"
                    failures[arxiv_id] = reason
                    log_row(arxiv_id, "fail", size, served, reason)
                    print(f"    FAILED: {reason}", flush=True)

    except Stop as exc:
        stop_reason = str(exc)

    except KeyboardInterrupt:
        stop_reason = "interrupted by user"

    finally:
        log.close()
        shutil.rmtree(staging, ignore_errors=True)

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print(f"Saved this run:  {saved}")
    print(f"Downloaded:      {downloaded_bytes / 2**20:.1f} MB")
    print(f"Failed:          {len(failures)}")
    print(f"Present now:     {sum(already_done(output_dir, i) for i in ids)} / {len(ids)}")

    if stop_reason:
        print(f"STOPPED EARLY:   {stop_reason}")

    print("=" * 70)

    failed_file = output_dir / "failed_ids.txt"

    if failures:

        with failed_file.open("w", encoding="utf-8") as f:
            for arxiv_id in ids:
                if arxiv_id in failures:
                    f.write(f"{arxiv_id}\t{failures[arxiv_id]}\n")

        print()
        print("PROBLEMS")

        for arxiv_id, reason in failures.items():
            print(f"{arxiv_id}: {reason}")

        print()
        print("Failure report saved to:")
        print(failed_file)

    elif failed_file.exists() and not stop_reason:
        failed_file.unlink()

    if stop_reason:
        sys.exit(2)


if __name__ == "__main__":
    main()
