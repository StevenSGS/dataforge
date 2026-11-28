"""CVE product classification and the quality metrics derived from it."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from dataforge.pipeline.it_infrastructure import (
    CVE_PRODUCTS,
    UNCLASSIFIED,
    detect_cve_product,
)

# Real summaries, copied verbatim from the NIST CVE export shipped with the demo.
REAL_SUMMARIES = [
    (
        "A cross-site request forgery vulnerability in Jenkins Google Compute Engine "
        "Plugin 4.1.1 and earlier in ComputeEngineCloud#doProvision could be used to "
        "provision new agents.",
        "Jenkins",
    ),
    (
        "MediaWiki before 1.19.4 and 1.20.x before 1.20.3 contains an error in the "
        "api.php script which allows remote attackers to obtain sensitive information.",
        "MediaWiki",
    ),
    (
        "Multiple cross-site scripting vulnerabilities in Tiki 8.0 RC1 and earlier allow "
        "remote attackers to inject arbitrary web script or HTML via the path info to "
        "(1) tiki-remind_password.",
        "Sin clasificar",
    ),
    (
        "Cross-site Scripting (XSS) in Piwik before 1.10.1 allows remote attackers to "
        "inject arbitrary web script or HTML via unspecified vectors.",
        "Piwik",
    ),
    (
        "Microsoft Internet Explorer 6 through 8 does not properly handle objects in "
        "memory, which allows remote attackers to execute arbitrary code.",
        "Internet Explorer",
    ),
]


@pytest.mark.parametrize(("summary", "expected"), REAL_SUMMARIES)
def test_real_summaries_are_classified(summary: str, expected: str):
    result = detect_cve_product(summary) or UNCLASSIFIED
    assert result == expected


def test_unknown_summary_returns_none_not_a_fake_product():
    assert detect_cve_product("The widget has an unspecified problem.") is None
    assert detect_cve_product("") is None


def test_word_boundaries_stop_php_matching_api_php():
    """A bare "php" matched "api.php" and absorbed 10.8k unrelated CVEs."""
    assert detect_cve_product("An error in the api.php script allows attackers.") is None


def test_longest_token_wins():
    summary = "A flaw in the Apache HTTP Server component on Windows allows escalation."
    assert detect_cve_product(summary) == "Apache HTTP Server"


def test_two_vendors_become_multi_platform():
    summary = "A shared vulnerability affects Microsoft Windows and Apple macOS alike."
    assert detect_cve_product(summary) == "Multi-platform"


def test_catalogue_is_broad_enough():
    assert len(CVE_PRODUCTS) >= 40
    vendors = {vendor for vendor, _family, _tokens in CVE_PRODUCTS.values()}
    assert len(vendors) >= 25
    for product, (_vendor, family, tokens) in CVE_PRODUCTS.items():
        assert tokens, f"{product} sin tokens"
        assert family, f"{product} sin familia"


def test_every_catalogue_product_has_a_vendor_and_family():
    from dataforge.pipeline.it_infrastructure import PRODUCT_FAMILY_MAP, VENDOR_MAP

    for product, (vendor, family, _tokens) in CVE_PRODUCTS.items():
        assert VENDOR_MAP[product] == vendor
        assert PRODUCT_FAMILY_MAP[product] == family


def _cve_csv(path: Path, rows: list[tuple[str, str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["", "mod_date", "pub_date", "cvss", "cwe_code", "cwe_name", "summary"])
        for index, (published, summary, cvss) in enumerate(rows, start=1):
            writer.writerow([index, published, published, cvss, "CWE-79", "XSS", summary])
    return path


def test_unclassified_rows_are_bucketed_separately(tmp_path: Path):
    from dataforge.pipeline.it_infrastructure import _process_cve

    path = _cve_csv(
        tmp_path / "cve.csv",
        [
            ("2024-03-01 10:00:00", "Windows SMB allows remote code execution.", "9.8"),
            ("2024-03-02 10:00:00", "An obscure component misbehaves.", "5.0"),
            ("2024-03-03 10:00:00", "Another obscure component misbehaves.", "4.0"),
        ],
    )
    rows = _process_cve(path)
    products = {row["product_name"] for row in rows}
    assert "Windows" in products
    assert UNCLASSIFIED in products
    assert "Unknown" not in products


def test_coverage_metric_matches_the_classified_share(tmp_path: Path):
    from dataforge.pipeline.it_infrastructure import _process_cve

    path = _cve_csv(
        tmp_path / "cve.csv",
        [
            ("2024-03-01 10:00:00", "Windows SMB flaw.", "9.8"),
            ("2024-03-02 10:00:00", "Linux kernel race.", "6.0"),
            ("2024-03-03 10:00:00", "Something nobody recognises.", "4.0"),
            ("2024-03-04 10:00:00", "Something else unrecognised.", "3.0"),
        ],
    )
    rows = _process_cve(path)
    coverage = [r for r in rows if r["metric_name"] == "cve_classification_coverage_pct"]
    assert len(coverage) == 1
    assert float(coverage[0]["metric_value"]) == pytest.approx(50.0)
    assert coverage[0]["raw_record_count"] == 4


def test_unclassified_rows_are_flagged_for_quality(tmp_path: Path):
    from dataforge.pipeline.it_infrastructure import _process_cve

    path = _cve_csv(
        tmp_path / "cve.csv",
        [("2024-03-01 10:00:00", "Unrecognised widget.", "5.0")],
    )
    rows = _process_cve(path)
    unclassified = [r for r in rows if r["product_name"] == UNCLASSIFIED]
    assert unclassified
    assert all(r["quality_flag"] == "unmapped_summary" for r in unclassified)
