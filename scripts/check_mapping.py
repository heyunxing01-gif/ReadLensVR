"""Exercise BWA, SAMtools and ReadLensVR with a deterministic artificial fixture."""
import argparse
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SEED = 125908
OFFSET, WIDTH = 1200, 50
LENGTH, PAIRS = 100, 24


def generate(out):
    rng = random.Random(SEED)
    reference = "".join(rng.choices("ACGT", k=2400))
    target = reference[OFFSET:OFFSET + WIDTH]
    ref, query = out / "reference.fa", out / "target.fa"
    r1, r2 = out / "R1.fastq", out / "R2.fastq"
    ref.write_text(f">artificial\n{reference}\n", encoding="ascii", newline="\n")
    query.write_text(f">window\n{target}\n", encoding="ascii", newline="\n")

    # Each pair spans the window with exactly one mate, alternating by half.
    # Plant four high-quality observations and one distinct low-quality call.
    with r1.open("x", encoding="ascii", newline="\n") as first, r2.open("x", encoding="ascii", newline="\n") as second:
        for i in range(PAIRS):
            span = 235 + i % 9
            reverse = i >= PAIRS // 2
            start = OFFSET - 13 - 2 * (i % (PAIRS // 2))
            if reverse:
                start -= span - LENGTH
            fragment = list(reference[start:start + span])
            quality = ["I"] * span  # Q40
            if i in (0, 1, 12, 13, 14):
                j = OFFSET - start + (35 if i == 14 else 16)
                fragment[j] = "ACGT"[("ACGT".index(fragment[j]) + 1) % 4]
                if i == 14:
                    quality[j] = "+"  # Q10
            left = "".join(fragment[:LENGTH])
            right = "".join(fragment[-LENGTH:]).translate(str.maketrans("ACGT", "TGCA"))[::-1]
            first.write(f"@toy{i:02}/1\n{left}\n+\n{''.join(quality[:LENGTH])}\n")
            second.write(f"@toy{i:02}/2\n{right}\n+\n{''.join(quality[-LENGTH:][::-1])}\n")
    return ref, query, r1, r2


def table(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


def verify(result):
    summary = json.loads((result / "summary.json").read_text(encoding="utf-8"))
    counts = summary["counts"]
    expected = dict(overlapping_reads=24, full_reads=24, full_exact=19,
                    full_mismatches=5, full_reads_reverse_complemented=12,
                    full_duplicates=0, positions_with_nonref=1)
    observed = {key: counts[key] for key in expected}
    print("Expected", expected)
    print("Observed", observed)
    if observed != expected:
        raise SystemExit("Unexpected read counts. Check the mapping logs.")
    raw = sorted((int(r["position"]), int(r["phred"])) for r in table(result / "mismatches.tsv"))
    if raw != [(17, 40)] * 4 + [(36, 10)]:
        raise SystemExit(f"Unexpected raw (position, quality) calls: {raw}")
    sites = table(result / "sites.tsv")
    if len(sites) != WIDTH:
        raise SystemExit("Unexpected number of reference positions")
    for pos, row in enumerate(sites, start=1):
        expected_site = (pos, PAIRS, PAIRS - int(pos == 36), 4 if pos == 17 else 0)
        actual = tuple(int(row[k]) for k in ("position", "raw_depth", "depth", "nonref_count"))
        if actual != expected_site:
            raise SystemExit(f"Site check failed. Expected {expected_site}, observed {actual}")
        expected_bases = {b: 0 for b in "ACGT"}
        expected_bases[row["reference"]] = expected_site[2] - expected_site[3]
        if pos == 17:
            expected_bases["T"] = 4
        if any(int(row[b]) != n for b, n in expected_bases.items()):
            raise SystemExit(f"Unexpected base counts at position {pos}")
    if not (result / "report.html").is_file():
        raise SystemExit("Missing HTML report")
    print("PASS. Synthetic control at position 17 retained 4/24 non-reference calls.")
    print("The Q10 mismatch at position 36 was filtered, leaving 0/23.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    for program in ("bash", "bwa", "samtools"):
        if not shutil.which(program):
            parser.error(f"{program} is missing from PATH")
    out = args.output.absolute()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("Output exists. Choose a new directory.")
    ref, query, r1, r2 = generate(out)
    for file in (ref, query, r1, r2):
        shipped = ROOT / "examples" / "positive" / file.name
        if file.read_bytes() != shipped.read_bytes():
            raise SystemExit(f"Regenerated input differs from the packaged example: {file.name}")
    mapping, result = out / "mapping", out / "results"
    subprocess.run(["bash", ROOT / "scripts/map_pairs.sh", ref, r1, r2, mapping, "1"],
                   cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-B", "-m", "readlensvr", "--reference", ref,
                    "--alignment", mapping / "marked.bam", "--target", query,
                    "--out", result], cwd=ROOT, check=True)
    verify(result)
    print("Open", result / "report.html")


if __name__ == "__main__":
    main()
