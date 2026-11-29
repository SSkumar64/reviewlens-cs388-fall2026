import csv
import itertools
import random
import tempfile
import unittest
from pathlib import Path
from reviewlens.data import load_and_deduplicate, tokens
from reviewlens.duplicates import detect_families, shingle_set
from reviewlens.splits import assign_grouped, build_manifests, validate_manifest

def row(index, text, category="a", label="OR", family=None, rating=5):
    return {"row_id": f"{index:064x}", "family_id": family or f"family-{index}", "text": text, "category": category, "label": label, "y": int(label=="CG"), "rating": rating, "raw_row_number": index+2, "n_words": len(tokens(text))}

class DataTests(unittest.TestCase):
    def raw(self, records):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path=Path(directory.name)/"input.csv"
        with path.open("w",encoding="utf-8",newline="") as stream:
            writer=csv.writer(stream); writer.writerow(["category","rating","label","text_"]); writer.writerows(records)
        return path

    def test_deduplicate_preserves_first_and_metadata(self):
        rows,dropped,audit=load_and_deduplicate(self.raw([["a",5,"OR","Nice  product"],["b",1,"OR","nice product"]]))
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]["text"],"Nice  product")
        self.assertEqual(audit["raw_rows"],2); self.assertEqual(audit["normalized_duplicate_metadata_groups"],1)
        self.assertEqual(dropped[0]["dropped_rating"],1)

    def test_conflicting_labels_rejected(self):
        with self.assertRaisesRegex(ValueError,"Conflicting"):
            load_and_deduplicate(self.raw([["a",5,"OR","same"],["a",5,"CG","SAME"]]))

    def test_invalid_labels_ratings_empty_checksum(self):
        for record in [["a",5,"bad","text"],["a","nan","OR","text"],["a",6,"OR","text"],["a",2.5,"OR","text"],["a",5,"OR"," "]]:
            with self.subTest(record=record),self.assertRaises(ValueError):
                load_and_deduplicate(self.raw([record]))
        with self.assertRaisesRegex(ValueError,"checksum"):
            load_and_deduplicate(self.raw([["a",5,"OR","text"]]),"incorrect")

class DuplicateTests(unittest.TestCase):
    def test_prefix_index_matches_exhaustive_jaccard(self):
        rng=random.Random(42)
        rows=[]
        for base in range(15):
            words=[f"w{rng.randrange(100)}" for _ in range(18)]
            for replacement in ["same",f"variant{base}","other"]:
                rows.append(row(len(rows)," ".join(words[:-1]+[replacement])))
        for threshold in [0.5,0.85,1.0]:
            copy=[dict(item) for item in rows]
            edges,_=detect_families(copy,threshold,10)
            actual={frozenset((edge["left_row_id"],edge["right_row_id"])) for edge in edges}
            expected=set()
            for left,right in itertools.combinations(rows,2):
                a,b=shingle_set(tokens(left["text"])),shingle_set(tokens(right["text"]))
                if len(a & b)/len(a | b) >= threshold:
                    expected.add(frozenset((left["row_id"],right["row_id"])))
            self.assertEqual(actual,expected)

    def test_short_token_match_and_transitive_family(self):
        rows=[row(1,"Good product!"),row(2,"GOOD, product."),row(3,"Unrelated item")]
        edges,audit=detect_families(rows)
        self.assertEqual(len(edges),1); self.assertEqual(rows[0]["family_id"],rows[1]["family_id"])
        self.assertNotEqual(rows[0]["family_id"],rows[2]["family_id"])
        self.assertEqual(audit["largest_family"],2)

class SplitTests(unittest.TestCase):
    def records(self):
        return [row(i,f"text {i}",category="a" if i<100 else "b",label="OR" if i%2 else "CG") for i in range(200)]

    def test_reproducible_stratified_and_family_safe(self):
        rows=self.records()
        rows[1]["family_id"]=rows[0]["family_id"]
        roles=["train","validation","test"]; proportions=[0.7,0.15,0.15]
        a=assign_grouped(rows,roles,proportions)
        b=assign_grouped(list(reversed(rows)),roles,proportions)
        self.assertEqual(a,b); self.assertEqual(a[rows[0]["row_id"]],a[rows[1]["row_id"]])
        validate_manifest(rows,a)
        self.assertEqual(set(a),{r["row_id"] for r in rows})
        with self.assertRaises(ValueError):
            validate_manifest(rows,{rows[0]["row_id"]:"train",rows[1]["row_id"]:"test"})

    def test_loco_quarantines_related_source_rows(self):
        rows=self.records()
        rows[0]["family_id"]=rows[100]["family_id"]="cross-category"
        protocol={"protocol_version":"test","dataset":{"sha256":"fixture"},"seed":42,"iid_split":{"train":0.7,"validation":0.15,"test":0.15},"category_shift":{"source_split":[0.7,0.15,0.15]}}
        manifests,summary,quarantine=build_manifests(rows,protocol)
        self.assertEqual(len(manifests),3); self.assertEqual(len(quarantine),2)
        for category in ["a","b"]:
            assignment={r["row_id"]:r["role"] for r in manifests["loco__"+category]}
            validate_manifest(rows,assignment,category)
            other=rows[100] if category=="a" else rows[0]
            self.assertNotIn(other["row_id"],assignment)

if __name__=="__main__":
    unittest.main()
