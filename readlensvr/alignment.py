"""Project aligned reads to a reference interval and count fragment support."""
import gzip
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from contextlib import contextmanager

from .regions import revcomp


@contextmanager
def stream(path, region):
    if path.suffix.lower() == ".bam":
        if not shutil.which("samtools"):
            raise ValueError("BAM input requires samtools on PATH and an accompanying index")
        command = ["samtools", "view", "-h", str(path.resolve()), region.location]
        with subprocess.Popen(command, stdout=subprocess.PIPE, encoding="utf-8") as proc:
            try:
                yield proc.stdout
            finally:
                proc.stdout.close()
            if proc.wait():
                raise ValueError("samtools view failed. Check the BAM, index and region.")
    else:
        if not path.name.lower().endswith((".sam", ".sam.gz")):
            raise ValueError("Use .sam, .sam.gz or an indexed .bam")
        opener = gzip.open if path.suffix.lower() == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as f:
            yield f


def project(fields, target, min_mapq):
    name, flags, _, start, mapping, cigar = fields[:6]
    flag, start, mq = int(flags), int(start), int(mapping)
    if not 0 <= mq <= 255 or start < 1 or flag < 0 or name == "*":
        raise ValueError(f"Invalid mapped SAM fields for {name}")
    ops = re.findall(r"([1-9][0-9]*)([MIDNSHP=X])", cigar)
    if not ops or "".join(n + op for n, op in ops) != cigar:
        raise ValueError(f"Malformed or unsupported CIGAR for {name}: {cigar}")
    span = sum(int(n) for n, op in ops if op in "MDN=X")
    if start + span - 1 > target.contig_size:
        raise ValueError(f"Alignment outside contig bounds for {name}")
    if start + span <= target.start or start > target.end:
        return None
    seq, qual = fields[9].upper(), fields[10]
    if len(seq) != sum(int(n) for n, op in ops if op in "MIS=X") or set(seq) - set("ACGTN"):
        raise ValueError(f"Missing/unsupported bases or CIGAR length mismatch for {name}")
    if qual != "*" and (len(seq) != len(qual) or not all(33 <= ord(ch) <= 126 for ch in qual)):
        raise ValueError(f"Invalid SAM quality string for {name}")
    length = len(target.reference)
    bases, qs = ["."] * length, [None] * length
    g, q, indel = start, 0, False
    for size, op in ops:
        n = int(size)
        if op in "M=XD":
            for site in range(max(g, target.start), min(g + n, target.end + 1)):
                j = site - target.start
                if op == "D":
                    bases[j], indel = "-", True
                else:
                    bases[j] = seq[q + site - g]
                    if qual != "*":
                        qs[j] = ord(qual[q + site - g]) - 33
        elif op == "I" and target.start < g <= target.end:
            indel = True
        if op in "MDN=X":
            g += n
        if op in "MIS=X":
            q += n
    if all(c in ".-" for c in bases):
        return None
    aligned = "".join(bases)
    if target.strand == "-":
        aligned, qs = revcomp(aligned), qs[::-1]
    paired = bool(flag & 1)
    if paired and (bool(flag & 64) == bool(flag & 128)):
        raise ValueError(f"Paired alignment needs a unique mate index: {name}")
    suffix = ("/1" if flag & 64 else "/2") if paired else ""
    rg = next((tag[5:] for tag in fields[11:] if tag.startswith("RG:Z:")), "")
    failures = []
    if flag & 1024:
        failures.append("duplicate")
    if flag & 512:
        failures.append("qc_fail")
    if paired and (not flag & 2 or flag & 8):
        failures.append("improper_pair")
    if mq == 255 or mq < min_mapq:
        failures.append("mapq_unavailable" if mq == 255 else "low_mapq")
    if qual == "*":
        failures.append("missing_qual")
    mismatches = sum(b in "ACGT" and b != r for b, r in zip(aligned, target.reference))
    return dict(id=name + suffix, group=rg, fragment=name,
                orientation="reverse_complement" if bool(flag & 16) != (target.strand == "-") else "same",
                duplicate=bool(flag & 1024), mapq=mq, status=";".join(failures) or "pass",
                seq=aligned, qual=qs, mismatches=mismatches, indel=indel,
                full=not indel and "." not in aligned and "-" not in aligned,
                exact=not indel and aligned == target.reference)


def collect(path, region, min_mapq):
    seen, reads, header = set(), [], {}
    with stream(path, region) as source:
        for lineno, line in enumerate(source, 1):
            fields = line.rstrip("\r\n").split("\t")
            if line.startswith("@SQ\t"):
                tags = dict(x.split(":", 1) for x in fields[1:])
                if "SN" not in tags or "LN" not in tags or tags["SN"] in header:
                    raise ValueError("Invalid SAM sequence dictionary")
                header[tags["SN"]] = int(tags["LN"])
            if line.startswith("@"):
                continue
            if len(fields) < 11:
                raise ValueError(f"Truncated SAM record on line {lineno}")
            if int(fields[1]) & (4 | 256 | 2048) or fields[2] != region.contig:
                continue
            if int(fields[3]) > region.end:
                continue
            read = project(fields, region, min_mapq)
            if read is None:
                continue
            key = read["group"], read["id"]
            if key in seen:
                raise ValueError(f"Repeated primary read ID in the same read group: {key}")
            seen.add(key)
            reads.append(read)
    if header.get(region.contig) != region.contig_size:
        raise ValueError("Require a matching @SQ contig name and length in the SAM/BAM header")
    if len({r["group"] for r in reads}) > 1:
        raise ValueError("Use one read group per report to avoid pooling samples")
    return sorted(reads, key=lambda r: (not r["full"], not r["mismatches"], r["mismatches"], r["id"]))


def frequency(reads, region, min_bq):
    """Each qualified fragment contributes at most one A/C/G/T call per position."""
    for j, ref in enumerate(region.reference):
        raw = 0
        calls = defaultdict(list)
        for read in reads:
            b, q = read["seq"][j], read["qual"][j]
            raw += b in "ACGTN"
            if read["status"] == "pass" and b in "ACGT" and q is not None and q >= min_bq:
                calls[read["group"], read["fragment"]].append(b)
        counts, conflicts, collapsed = Counter(), 0, 0
        for observations in calls.values():
            if len(set(observations)) != 1:
                conflicts += 1
            else:
                counts[observations[0]] += 1
                collapsed += len(observations) - 1
        depth = sum(counts.values())
        genomic = region.start + j if region.strand == "+" else region.end - j
        alt = depth - counts[ref]
        yield dict(position=j + 1, reference=ref, contig_position=genomic, raw_depth=raw, depth=depth,
                   **{b: counts[b] for b in "ACGT"}, nonref_count=alt,
                   nonref_frequency=round(alt / depth, 8) if depth else None,
                   collapsed=collapsed, conflicts=conflicts)
