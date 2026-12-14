# ReadLensVR

ReadLensVR shows read alignments, mismatches, base quality scores and fragment depth across a short DNA interval in an offline HTML report.

![ReadLensVR showing four pink T calls at position 17 and one orange C call at position 36 in the synthetic positive control](docs/images/synthetic-positive-control.png)

**Synthetic positive control.** The Q30 filter retains all four G→T calls at position 17 (4/24 fragments) and excludes the Q10 A→C call at position 36 (0/23 fragments).

[Download the interactive demo](https://github.com/heyunxing01-gif/ReadLensVR/releases/download/v0.1.0a1/ReadLensVR-synthetic-demo.html) and open it in a browser. The demo runs offline and contains only synthetic reads.

**Alpha release · 0.1.0a1**

Review one sample and one interval at a time. Use the report to inspect evidence before interpreting a mismatch. It does not call variants or infer biological activity.

## Choose a starting point

| Input | Requirements | First step |
| --- | --- | --- |
| Small SAM example or an existing SAM/SAM.gz | Python 3.10+ | [Run the SAM example](#try-the-synthetic-example) |
| Indexed BAM | Python 3.10+ and SAMtools | [Select the interval](#inputs) |
| Paired FASTQ | Linux or WSL, Python 3.10+, BWA, SAMtools, Bash and GNU coreutils | [Install the mapping tools](#install-the-mapping-tools) |

Download and unpack the [source archive](https://github.com/heyunxing01-gif/ReadLensVR/archive/refs/heads/main.zip) or clone the repository. Run the commands below from the project root. Report contents stay on your machine.

## Install the mapping tools

The [environment file](environment.yml) installs Python 3.11, BWA 0.7.18 and SAMtools 1.20 in an isolated environment. Use Linux or WSL with Micromamba and a network connection for package installation.

```bash
micromamba create -y --strict-channel-priority -f environment.yml
micromamba run -n readlensvr python3 scripts/check_mapping.py synthetic-check
```

Alternatively, with Conda, run `conda env create -f environment.yml` and `conda activate readlensvr`, then `python3 scripts/check_mapping.py synthetic-check`. If the tools are already on PATH, run the last command directly. The remaining mapping commands assume an active environment. Installing the Python package alone does not install either external binary.

## Positive control

Open `synthetic-check/results/report.html` after a successful check. The [paired FASTQ example](examples/positive) contains a 2,400-base artificial reference, a 50-base target and 24 pairs of 100-base reads. The check regenerates all four inputs with seed 125908, compares their bytes with the bundled files, runs the mapping pipeline and verifies all 50 positions. Use a new output folder each time.

| Target position | Simulated observations | Expected after filtering at Q30 |
| --- | --- | --- |
| 17 | Four G to T mismatches at Q40, two in each orientation | 4 of 24 fragments support T (16.67%) |
| 36 | One A to C mismatch at Q10 | 0 of 23 fragments support C |

All 24 spanning reads are displayed, including 19 exact matches. The viewer retains raw mismatch colors even where a base failed quality filtering. These programmed differences test the software. They carry no biological interpretation.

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

The filenames above represent local inputs. For a manual run on the synthetic positive control, use `examples/positive/reference.fa`, `examples/positive/R1.fastq`, `examples/positive/R2.fastq` and `examples/positive/target.fa`.

## Public database links

[NCBI assembly GCA_048931615.1](https://www.ncbi.nlm.nih.gov/datasets/genome/GCA_048931615.1/), [ENA run SRR32364460](https://www.ebi.ac.uk/ena/browser/view/SRR32364460) and [NCBI BioSample SAMN46860536](https://www.ncbi.nlm.nih.gov/biosample/SAMN46860536) are external records for reference. No reads or results from these records are bundled or downloaded by the examples. The records are not a validated positive control for a variant or DGR activity.

## Counting rules

1. Retain mapped primary records with at least one aligned base in the interval. Coordinates follow the displayed target. The full-read subset requires a base at every reference position, without an internal insertion or deletion. An N is covered but cannot count as an exact match. Only A/C/G/T substitutions count as mismatches. Read orientation is relative to the displayed target.
2. Raw depth includes aligned N bases. Soft clips, gaps and skips contribute no bases. Inserted bases are omitted from the reference grid. Indels are flagged for inspection and are outside the scope of the substitution counts.
3. For the filtered depth, exclude duplicate flags, failed QC, improper paired alignments, missing qualities and unknown or low mapping quality. Defaults are `--min-mapq 30` and `--min-bq 30`. Retain A/C/G/T calls at or above both thresholds. These are configurable review settings.
4. Within each position, group qualified calls by read group and fragment name. Count agreeing mates once. Exclude the fragment at that position if qualified mates disagree. Filter before collapsing. A fragment may contribute at other positions.
5. Sum all non-reference A/C/G/T calls and divide by filtered fragment depth. A blank frequency means zero passing coverage. Separate A/C/G/T columns retain individual counts.

## Read the alignment

- **Spanning reads** shows reads that cover the full interval without internal insertions or deletions. **All reads** includes partial coverage.
- **As read** means the original read orientation matches the displayed target. **Rev. comp.** indicates that the viewer reverse-complemented the read and reversed its quality scores.
- **Dup.** indicates a duplicate flag in the input alignment. It does not establish that two reads came from a single original molecule.
- **Mismatch columns only** keeps columns containing at least one mismatch among the selected reads. The colors identify the observed bases, including calls below the quality threshold.
- Hover over or tap a base to compare the raw read depth with the filtered fragment depth and A/C/G/T counts. In the positive control, compare the Q40 calls at position 17 with the Q10 call at position 36.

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
