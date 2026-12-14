"""Look up a single reference interval in the requested orientation."""
import gzip
import re
from dataclasses import dataclass


def revcomp(seq):
    return seq.translate(str.maketrans("ACGTN", "TGCAN"))[::-1]


def fasta(path):
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    seen, parts, name = set(), [], None
    with opener(path, "rt", encoding="utf-8-sig") as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if name is not None:
                    if not parts:
                        raise ValueError(f"Empty sequence for {name}")
                    yield name, "".join(parts)
                fields = line[1:].split()
                if not fields or fields[0] in seen:
                    raise ValueError("FASTA IDs must be nonempty and unique")
                name, parts = fields[0], []
                seen.add(name)
            elif name is None or not re.fullmatch("[ACGTRYSWKMBDHVN]+", line.upper()):
                raise ValueError(f"Expected a DNA FASTA file: {path.name}")
            else:
                parts.append(line.upper())
    if not parts:
        raise ValueError("Missing or empty FASTA record")
    yield name, "".join(parts)


@dataclass(frozen=True)
class Region:
    contig: str
    start: int
    end: int
    strand: str
    reference: str
    contig_size: int

    @property
    def location(self):
        return f"{self.contig}:{self.start}-{self.end}"


def locate(reference, *, target=None, region=None, strand=None):
    """Reject absent, repeated and strand-ambiguous targets. Coordinates are 1-based."""
    if (target is None) == (region is None):
        raise ValueError("Supply either a target FASTA or explicit coordinates")
    hit = None
    if target is not None:
        if strand is not None:
            raise ValueError("Use --strand only with --region. Target orientation follows the FASTA.")
        queries = list(fasta(target))
        if len(queries) != 1 or set(queries[0][1]) - set("ACGT"):
            raise ValueError("Target FASTA must contain one unambiguous DNA sequence")
        query = queries[0][1]
        directions = [("+", query), ("-", revcomp(query))]
        for name, seq in fasta(reference):
            for sign, pattern in directions:
                i = seq.find(pattern)
                if i < 0:
                    continue
                if hit or seq.find(pattern, i + 1) >= 0:
                    raise ValueError("Multiple locations or orientations. Specify --region and --strand.")
                hit = Region(name, i + 1, i + len(query), sign, query, len(seq))
    else:
        m = re.fullmatch(r"(\S+):(\d+)-(\d+)", region)
        if not m or strand not in (None, "+", "-"):
            raise ValueError("Expected contig:start-end and strand + or -")
        contig, start, end = m[1], int(m[2]), int(m[3])
        for name, seq in fasta(reference):
            if name != contig:
                continue
            if not 1 <= start <= end <= len(seq):
                raise ValueError("Coordinates outside reference contig or reversed bounds")
            sub = seq[start - 1:end]
            if set(sub) - set("ACGT"):
                raise ValueError("Selected interval must contain only A/C/G/T")
            hit = Region(name, start, end, strand or "+",
                         revcomp(sub) if strand == "-" else sub, len(seq))
    if not hit:
        raise ValueError("Target or contig not found in reference")
    return hit
