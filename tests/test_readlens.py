"""All tests use fabricated reads and temporary directories."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from readlensvr.__main__ import main
from readlensvr.regions import locate, Region
from readlensvr.alignment import collect, project, frequency
from readlensvr.viewer import render

EX = Path(__file__).resolve().parents[1] / "examples"
REG = Region("toy", 1, 4, "+", "ACGT", 8)


def read(seq="ACGT", flag=0, name="r", q="IIII", cigar="4M", target=REG, mq=60):
    return project([name, str(flag), "toy", "1", str(mq), cigar, "*", "0", "0", seq, q], target, 30)


def sites(*rows):
    return list(frequency(rows, REG, 30))


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_target(self):
        loc = locate(EX/"reference.fa", target=EX/"target.fa")
        self.assertEqual(loc.location, "toy:3-16")
        self.assertEqual(loc, locate(EX/"reference.fa", region="toy:3-16"))

    def test_reverse_orientation_quality(self):
        ref = self.root/"r.fa"
        ref.write_text(">t\nAATC\n")
        query = self.root/"q.fa"
        query.write_text(">q\nGATT\n")
        region = locate(ref, target=query)
        self.assertEqual(region.strand, "-")
        r = read("AACC", 16, q="!,IJ", target=region)
        self.assertEqual((r["seq"], r["qual"], r["orientation"]), ("GGTT", [41,40,11,0], "same"))
        self.assertEqual(list(frequency([r],region,30))[0]["contig_position"],4)
        self.assertEqual(read(flag=16)["orientation"],"reverse_complement")

    def test_absent_ambiguous_and_invalid(self):
        ref, query = self.root/"ref", self.root/"q"
        ref.write_text(">t\nAAAACGT\n")
        for text in ("AAA","ACGT","CCC","ACN"):
            query.write_text(">q\n"+text+"\n")
            with self.assertRaises(ValueError):
                locate(ref, target=query)
        with self.assertRaises(ValueError):
            locate(ref, region="t:1-8")

    def test_duplicate_low_mapq_improper_and_failed_qc(self):
        rows = [read(flag=1024), read(mq=5), read(mq=255), read(flag=65), read(flag=512)]
        s = sites(*rows)[0]
        self.assertEqual((s["raw_depth"],s["depth"],s["nonref_frequency"]), (5,0,None))
        self.assertEqual(rows[0]["status"], "duplicate")

    def test_overlap_agreement_conflict_and_base_filter(self):
        left = read(flag=99)
        right = read("ATGT",flag=147)
        data = sites(left,right)
        self.assertEqual((data[0]["collapsed"],data[0]["depth"]), (1,1))
        self.assertEqual((data[1]["conflicts"],data[1]["depth"]), (1,0))
        data = sites(left,read("ATGT",flag=147,q="I!II"))
        self.assertEqual((data[1]["C"],data[1]["depth"]), (1,1))

    def test_many_alternatives(self):
        data = sites(read(),read("GCGT",name="b"),read("TCGT",name="c"))
        self.assertEqual([data[0][x] for x in ("A","C","G","T","nonref_count")],[1,0,1,1,2])

    def test_missing_values_and_unknowns(self):
        self.assertIsNone(sites()[0]["nonref_frequency"])
        self.assertEqual(sites(read(q="*"))[0]["depth"],0)
        unknown = read("NCGT")
        self.assertFalse(unknown["exact"])
        self.assertEqual(unknown["mismatches"],0)
        self.assertEqual(sites(unknown)[0]["depth"],0)

    def test_cigar(self):
        clipped = read("AACGT",q="!IIII",cigar="1S2=2M")
        self.assertEqual(clipped["qual"],[40]*4)
        self.assertTrue(clipped["exact"])
        inserted = read("AGCGT",q="IIIII",cigar="1M1I3M")
        self.assertTrue(inserted["indel"])
        self.assertFalse(inserted["full"] or inserted["exact"])
        self.assertEqual(read("AGT",q="III",cigar="1M1D2M")["seq"],"A-GT")
        self.assertEqual(read("AGT",q="III",cigar="1M1N2M")["seq"],"A.GT")
        with self.assertRaises(ValueError):
            read(cigar="3M")

    def test_bad_header_or_ids(self):
        sam = self.root/"bad.sam"
        r = "r\t0\ttoy\t1\t60\t4M\t*\t0\t0\tACGT\tIIII\n"
        for s in ("@SQ\tSN:toy\tLN:8\n"+r+r, "@SQ\tSN:toy\tLN:6\n"+r, r):
            sam.write_text(s)
            with self.assertRaises(ValueError):
                collect(sam,REG,30)

    def test_embedded_data_escaped(self):
        self.assertNotIn("</script><img", render({"id":"</script><img src=a>"}))

    def test_english_report(self):
        html = render({})
        self.assertIn('<html lang="en">', html)
        for label in ("Spanning reads", "All reads", "Mismatch columns only",
                      "Show base quality", "Hide duplicates", "Search by read ID",
                      "No reads match your filters.", "How to read this report"):
            self.assertIn(label, html)
        self.assertNotRegex(html, r"[\u3000-\u303f\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]")

    def test_demo_and_no_overwrite(self):
        out = self.root/"demo"
        cli = ["--reference",str(EX/"reference.fa"),"--alignment",str(EX/"reads.sam"),
               "--target",str(EX/"target.fa"),"--out",str(out)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(cli),0)
        counts = json.loads((out/"summary.json").read_text())["counts"]
        self.assertEqual([counts[x] for x in ("overlapping_reads","full_reads","full_exact","full_mismatches")],
                         [8,6,4,3])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(cli)
        self.assertIn("ReadLensVR",(out/"report.html").read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()
