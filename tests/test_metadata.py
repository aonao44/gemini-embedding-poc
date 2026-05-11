from drawing_poc.metadata import parse_metadata


def test_parse_metadata_extracts_product_name_and_thickness() -> None:
    metadata = parse_metadata("01_エッジトリムプラス_1.6mm.png")
    assert metadata["product_name"] == "エッジトリムプラス"
    assert metadata["thickness"] == "1.6mm"


def test_parse_metadata_normalizes_full_width_text() -> None:
    metadata = parse_metadata("17_トリムシール_板厚1.6ｍｍ用（対応板厚1.2～1.6mm）.png")
    assert metadata["product_name"] == "トリムシール"
    assert metadata["thickness"] == "1.6mm"


def test_parse_metadata_without_thickness_keeps_empty_value() -> None:
    metadata = parse_metadata("25_ストレートピース.png")
    assert metadata["product_name"] == "ストレートピース"
    assert metadata["thickness"] == ""

