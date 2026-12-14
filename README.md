# ReadLensVR

ReadLensVR shows which sequencing reads support a short DNA interval. Inspect individual mismatches, base quality scores, duplicate flags and fragment counts in a self-contained HTML report.

**Alpha release · 0.1.0a1** Review one sample and one interval at a time. Use the report to inspect evidence before interpreting a mismatch. It does not call variants or infer biological activity.

## Try the synthetic example

Use Python 3.10 or later from the unpacked source directory. Reading SAM files uses only the Python standard library.

```bash
python -m readlensvr --reference examples/reference.fa --target examples/target.fa --alignment examples/reads.sam --out demo
```

Open `demo/report.html` locally. Of the eight toy reads, six span the target, four match exactly, and one of the six has a duplicate flag. Select **Mismatch columns only** to focus on substitutions and **Show base quality** to display Phred scores. **Hide duplicates** hides reads marked as duplicates. These controls change only the display. All example sequences and identifiers are artificial.

For a local installation use `python -m pip install .`. The installed command is `readlensvr`. The optional mapping helper and example files remain in the source directory.

## Inputs

- Provide the original mapping reference and an alignment. Use a SAM or SAM.gz with an @SQ header, or a sorted indexed BAM with SAMtools on PATH. The reference contig name and length must match the alignment header. A length check cannot establish sequence identity.
- Use `--target query.fa` for a single A/C/G/T sequence. The full query must occur exactly once across both reference strands. This requirement applies only to locating the query in the reference. Reads with mismatches and partial coverage are retained.
- Alternatively use `--region toy:3-16 --strand +` in place of `--target`. Coordinates are 1-based and inclusive. Use `--strand -` to reverse the target, bases and base qualities together. Select explicit coordinates for repeated or palindromic targets.
- Use one sample and one read group per report. Supply unique primary read names, with standard mate flags on paired records. Existing duplicate flags are respected. The Python reader does not infer duplicates.
- Choose a fresh output directory. Check that `summary.json` was written before treating the report as complete.

## Starting with paired FASTQ

On Linux or WSL with Bash, GNU coreutils, BWA and SAMtools available on PATH, use the helper from the source tree. Use a plain uncompressed reference FASTA and matched R1/R2 files in identical order. The helper builds indexes on a local copy, aligns against the complete reference with BWA-MEM and runs SAMtools fixmate, sort, markdup, quickcheck, index and flagstat. It retains a duplicate-marked BAM, indexes and logs in a new directory. Input FASTQ files may be gzipped. Review the log and verify read totals independently.

```bash
bash scripts/map_pairs.sh reference.fa sample_R1.fastq.gz sample_R2.fastq.gz mapping 4
python3 -m readlensvr --reference mapping/reference.fa --target query.fa --alignment mapping/marked.bam --out results
```

The example filenames above describe your local inputs. The source archive ships only the small, synthetic aligned SAM example. BWA and SAMtools are external dependencies.

## Counting rules

1. Retain mapped primary records with at least one aligned base in the interval. Coordinates follow the displayed target. The full-read subset requires a base at every reference position, without an internal insertion or deletion. An N is covered but cannot count as an exact match. Only A/C/G/T substitutions count as mismatches. Read orientation is relative to the displayed target.
2. Raw depth includes aligned N bases. Soft clips, gaps and skips contribute no bases. Inserted bases are omitted from the reference grid. Indels are flagged for inspection and are outside the scope of the substitution counts.
3. For the filtered depth, exclude duplicate flags, failed QC, improper paired alignments, missing qualities and unknown or low mapping quality. Defaults are `--min-mapq 30` and `--min-bq 30`. Retain A/C/G/T calls at or above both thresholds. These are configurable review settings.
4. Within each position, group qualified calls by read group and fragment name. Count agreeing mates once. Exclude the fragment at that position if qualified mates disagree. Filter before collapsing. A fragment may contribute at other positions.
5. Sum all non-reference A/C/G/T calls and divide by filtered fragment depth. A blank frequency means zero passing coverage. Separate A/C/G/T columns retain individual counts.

## Results

| File | Scope |
| --- | --- |
| report.html | Offline report with search, orientation labels, read filters and position details |
| reads.tsv | All primary overlapping reads projected into reference columns. A period indicates no coverage and a dash indicates a deletion |
| mismatches.tsv | Raw substitutions with ID, position, quality and read-level status. A passing read can still have low-quality bases |
| sites.tsv | Raw depth, filtered depth, base counts, non-reference fraction, collapsed overlaps and conflicts |
| full.fasta | Reference followed by the full, target-oriented segments of spanning reads |
| summary.json | Input SHA-256 checksums, counts, thresholds, coordinates and runtime versions |

## Interpretation and privacy

The viewer relies on the input mapper for locus assignment. It cannot independently resolve the origin of reads shared by similar repeats. A unique target in the reference does not imply that every overlapping read is unambiguous. No repeat-specific rescoring, indel calling or statistical variant confirmation is performed. The report is intended for short targets, with memory proportional to interval length times read count.

Run `python -m unittest discover -s tests -v` from the source directory. All included tests use synthetic inputs. Real outputs contain sequence data and read identifiers. Keep them, their inputs and mapping logs outside the source tree. Import raw TSV columns as text when the read names come from untrusted sources.

No license has been specified for this version.
