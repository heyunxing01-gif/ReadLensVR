#!/usr/bin/env bash
# Map one pair of uncompressed or gzipped FASTQs to a plain FASTA.
# Requires Bash, GNU coreutils, BWA-MEM and SAMtools on PATH.
set -euo pipefail
export LC_ALL=C
unset CDPATH

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if (( $# < 4 || $# > 5 )); then
    printf 'Usage: bash %s reference.fasta R1.fastq.gz R2.fastq.gz NEW_OUTPUT_DIR [threads]\n' "$0" >&2
    exit 2
fi
threads=${5-4}
[[ $threads =~ ^[1-9][0-9]*$ ]] || fail 'threads must be a positive integer'
for tool in bwa samtools realpath; do
    command -v "$tool" >/dev/null || fail "$tool is missing from PATH"
done
for file in "$1" "$2" "$3"; do
    [[ -f $file && -r $file && -s $file ]] || fail "Missing, empty or unreadable input: $file"
done
[[ ! $1 -ef $2 && ! $1 -ef $3 && ! $2 -ef $3 ]] || fail 'Use three distinct input files'
ref=$(realpath -e -- "$1")
r1=$(realpath -e -- "$2")
r2=$(realpath -e -- "$3")
[[ $(head -c 1 -- "$ref") == '>' ]] || fail 'Use an uncompressed reference FASTA'

# A new directory keeps BWA sidecars and sort scratch files away from inputs.
mkdir -- "$4" || fail 'Choose a new output directory under an existing parent'
cd -- "$4"
export TMPDIR="$PWD"
printf 'Writing output to %s\n' "$PWD"
exec >mapping.log 2>&1
trap 'printf "Mapping failed at line %s. Outputs are incomplete.\n" "$LINENO" >&2' ERR
date -u
printf 'BWA threads: %s\n' "$threads"
samtools --version
cp -- "$ref" reference.fa
bwa index reference.fa
samtools faidx reference.fa

# Keep name-grouped mates together until fixmate has set their scores.
# Stream BAM on stdout only. BWA records its version on stderr on success.
bwa mem -t "$threads" -K 50000000 reference.fa "$r1" "$r2" 2>bwa.log |
    samtools fixmate -m -u - - |
    samtools sort -u -T sort_tmp - |
    samtools markdup -s -T markdup_tmp - marked.bam 2>markdup.log

samtools quickcheck -v marked.bam
samtools index marked.bam
samtools flagstat marked.bam >flagstat.txt
date -u
printf 'MAPPING_COMPLETE\n'
