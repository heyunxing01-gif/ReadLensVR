"""Command line entry point. No network access or runtime Python dependencies."""
import argparse
import csv
import hashlib
import json
import platform
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .alignment import collect, frequency
from .regions import locate
from .viewer import render


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_tsv(path, fields, records):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(records)


def mismatches(data):
    for row in data["reads"]:
        for i, (base, ref) in enumerate(zip(row["seq"], data["reference"])):
            if base in "ACGT" and base != ref:
                yield dict(id=row["id"], position=i+1, reference=ref, observed=base,
                           phred=row["qual"][i], full=row["full"], status=row["status"],
                           orientation=row["orientation"], mapq=row["mapq"])


def run(args):
    out = args.out
    if out.exists():
        raise ValueError("Output exists. Choose a new directory.")
    if not 0 <= args.min_bq <= 93 or not 0 <= args.min_mapq <= 254:
        raise ValueError("Use a base threshold of 0–93 and a mapping threshold of 0–254")
    region = locate(args.reference, target=args.target, region=args.region, strand=args.strand)
    reads = collect(args.alignment, region, args.min_mapq)
    sites = list(frequency(reads, region, args.min_bq))
    data = dict(**asdict(region), min_bq=args.min_bq, min_mapq=args.min_mapq, reads=reads, sites=sites)
    full = [r for r in reads if r["full"]]
    stats = {
        "overlapping_reads": len(reads), "full_reads": len(full),
        "full_exact": sum(r["exact"] for r in full),
        "full_duplicates": sum(r["duplicate"] for r in full),
        "full_mismatches": sum(r["mismatches"] for r in full),
        "full_reads_with_N": sum("N" in r["seq"] for r in full),
        "full_reads_reverse_complemented": sum(r["orientation"] == "reverse_complement" for r in full),
        "read_qc_pass": sum(r["status"] == "pass" for r in reads),
        "min_depth": min(s["depth"] for s in sites), "max_depth": max(s["depth"] for s in sites),
        "positions_with_nonref": sum(s["nonref_count"] > 0 for s in sites),
        "overlap_collapsed": sum(s["collapsed"] for s in sites),
        "overlap_conflicts": sum(s["conflicts"] for s in sites),
    }
    files = {"alignment": args.alignment, "reference": args.reference}
    if args.target:
        files["target"] = args.target
    report = dict(version=__version__, python=platform.python_version(), region=region.location,
                  strand=region.strand, min_bq=args.min_bq, min_mapq=args.min_mapq, counts=stats,
                  input_sha256={k: digest(v) for k, v in files.items()})
    html = render(data)
    out.mkdir(parents=True, exist_ok=False)
    write_tsv(out/"reads.tsv", ["id","group","orientation","duplicate","full","exact","indel",
                                "mapq","status","mismatches","seq"], reads)
    write_tsv(out/"sites.tsv", list(sites[0]), sites)
    write_tsv(out/"mismatches.tsv", ["id","position","reference","observed","phred","full",
                                    "status","orientation","mapq"], mismatches(data))
    with (out/"full.fasta").open("x", encoding="utf-8", newline="\n") as f:
        f.write(f">reference {region.location} ({region.strand})\n{region.reference}\n")
        for r in full:
            f.write(f">read|{r['id']}\n{r['seq']}\n")
    (out/"report.html").write_text(html, encoding="utf-8", newline="\n")
    (out/"summary.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(prog="readlensvr", description="Inspect support across one reference interval.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--reference", required=True, type=Path, help="Reference FASTA used to map the reads")
    parser.add_argument("--alignment", required=True, type=Path, help="SAM with @SQ or indexed BAM")
    q = parser.add_mutually_exclusive_group(required=True)
    q.add_argument("--target", type=Path, help="One target FASTA, unique on both strands combined")
    q.add_argument("--region", help="contig:start-end, 1-based inclusive")
    parser.add_argument("--strand", choices=["+", "-"], help="Orientation for --region (default +)")
    parser.add_argument("--min-bq", type=int, default=30, help="Minimum base quality (default 30)")
    parser.add_argument("--min-mapq", type=int, default=30, help="Minimum mapping quality (default 30)")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args(argv)
    try:
        stats = run(args)
    except (OSError, ValueError, EOFError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(stats, indent=2))
    print("Open", args.out/"report.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
