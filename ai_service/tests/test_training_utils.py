from pathlib import Path

from ai_service.synthetic import DISCLAIMER, generate
from ai_service.training.convert_rdd import convert_xml
from ai_service.training.validate_rdd import validate_dataset


def test_synthetic_generator_is_deterministic_and_labelled():
    first = generate(20, seed=7)
    assert first == generate(20, seed=7)
    assert all(row["provenance"] == DISCLAIMER for row in first)


def test_dataset_validation_and_conversion(tmp_path):
    for split in ("train", "val"):
        images = tmp_path / "images" / split; labels = tmp_path / "labels" / split
        images.mkdir(parents=True); labels.mkdir(parents=True)
        (images / "sample.jpg").write_bytes(b"fixture")
        (labels / "sample.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    assert validate_dataset(tmp_path) == []
    (tmp_path / "labels" / "val" / "sample.txt").write_text("9 2 0 0 0\n", encoding="utf-8")
    assert validate_dataset(tmp_path)

    xml = tmp_path / "one.xml"
    xml.write_text("<annotation><size><width>100</width><height>100</height></size><object><name>D00</name><bndbox><xmin>10</xmin><ymin>20</ymin><xmax>30</xmax><ymax>40</ymax></bndbox></object><object><name>Other</name><bndbox><xmin>1</xmin><ymin>1</ymin><xmax>2</xmax><ymax>2</ymax></bndbox></object></annotation>", encoding="utf-8")
    output = tmp_path / "converted.txt"
    assert convert_xml(xml, output, {"D00": 0, "D10": 1, "D20": 2, "D40": 3}) == 1
    assert output.read_text().startswith("0 0.20000000 0.30000000")
