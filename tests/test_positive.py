"""Verify the public test sequences without external tools or network access."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from readlensvr.regions import locate, revcomp
from scripts.check_mapping import generate


class SyntheticInputs(unittest.TestCase):
    def test_generated_files_and_known_calls(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "positive"
        with TemporaryDirectory() as tmp:
            paths = generate(Path(tmp))
            for path in paths:
                self.assertEqual(path.read_bytes(), (example/path.name).read_bytes())
        region = locate(example/"reference.fa", target=example/"target.fa")
        self.assertEqual(region.location, "artificial:1201-1250")
        calls = []
        for mate in (1, 2):
            lines = (example/f"R{mate}.fastq").read_text(encoding="ascii").splitlines()
            self.assertEqual(len(lines), 4*24)
            for i in range(24):
                name, seq, marker, qual = lines[4*i:4*i+4]
                self.assertEqual((name, marker), (f"@toy{i:02}/{mate}", "+"))
                self.assertEqual((len(seq), len(qual)), (100, 100))
                if (i < 12) != (mate == 1):
                    continue
                if mate == 2:
                    seq, qual = revcomp(seq), qual[::-1]
                offset = 13 + 2*(i % 12)
                for j, base in enumerate(region.reference):
                    if base != seq[offset+j]:
                        calls.append((j+1, base, seq[offset+j], ord(qual[offset+j])-33))
        self.assertEqual(calls, [(17, "G", "T", 40)]*4 + [(36, "A", "C", 10)])


if __name__ == "__main__":
    unittest.main()
