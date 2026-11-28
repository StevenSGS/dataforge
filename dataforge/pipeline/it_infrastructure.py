"""Star-schema construction for the IT-infrastructure demo.

This is the original ``build_dw_datasets.py`` with the same normalisation rules
and the same row counts, moved behind a function so the CLI can call it with an
explicit source directory instead of a hardcoded path next to the script.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

csv.field_size_limit(10_000_000)

NULL_LIKE = {"", "na", "n/a", "null", "none"}

STAGING_COLUMNS = [
    "observation_date",
    "product_name",
    "product_family",
    "client_name",
    "client_segment",
    "region_name",
    "vendor_name",
    "source_name",
    "metric_name",
    "metric_unit",
    "metric_value",
    "observation_type",
    "quality_flag",
    "source_file",
    "raw_record_count",
]

SURVEY_OS_MAP = {
    "Windows": "Windows",
    "MacOS": "macOS",
    "Ubuntu": "Linux",
    "Linux (non-WSL)": "Linux",
    "Windows Subsystem for Linux (WSL)": "Linux",
    "Android": "Android",
    "iOS": "iOS",
    "Debian": "Linux",
    "Arch": "Linux",
    "iPadOS": "iOS",
    "Fedora": "Linux",
    "Red Hat": "Linux",
    "NixOS": "Linux",
    "ChromeOS": "Chrome OS",
    "Pop!_OS": "Linux",
}

PRODUCT_FAMILY_MAP = {
    "Windows": "Desktop",
    "macOS": "Desktop",
    "Linux": "Desktop/Server",
    "Android": "Mobile",
    "iOS": "Mobile",
    "Chrome OS": "Desktop",
    "BlackBerry OS": "Mobile",
    "Series 40": "Mobile",
    "SymbianOS": "Mobile",
    "KaiOS": "Mobile",
    "Tizen": "Mobile",
    "Samsung": "Mobile",
    "LG": "Mobile",
    "bada": "Mobile",
    "Playstation": "Console",
    "Xbox": "Console",
    "Nintendo": "Console",
    "Sony Ericsson": "Mobile",
    "Nokia Unknown": "Mobile",
    "Unknown": "Unknown",
    "Other": "Other",
    "Multi-platform": "Security",
    "Infrastructure Resource Pool": "Operations",
}

VENDOR_MAP = {
    "Windows": "Microsoft",
    "Android": "Google",
    "iOS": "Apple",
    "macOS": "Apple",
    "Linux": "Linux Community",
    "Chrome OS": "Google",
    "BlackBerry OS": "BlackBerry",
    "Series 40": "Nokia",
    "SymbianOS": "Nokia",
    "KaiOS": "KaiOS Technologies",
    "Tizen": "Samsung",
    "Samsung": "Samsung",
    "LG": "LG",
    "Playstation": "Sony",
    "Xbox": "Microsoft",
    "Nintendo": "Nintendo",
    "Sony Ericsson": "Sony Ericsson",
    "Nokia Unknown": "Nokia",
    "bada": "Samsung",
    "Unknown": "Unknown Vendor",
    "Other": "Mixed Vendor",
    "Multi-platform": "Multiple Vendors",
    "Infrastructure Resource Pool": "Dataforge",
}

UNCLASSIFIED = "Sin clasificar"

# Vendor, family and the tokens that identify each product in a CVE summary.
# Patterns are matched on word boundaries: a bare "php" matched "api.php" and
# turned 10.8k unrelated CVEs into PHP, which is worse than leaving them out.
CVE_PRODUCTS = {
    "Windows": ("Microsoft", "Desktop", ("windows",)),
    "Internet Explorer": ("Microsoft", "Desktop", ("internet explorer",)),
    "Microsoft Edge": ("Microsoft", "Desktop", ("microsoft edge",)),
    "Microsoft Office": (
        "Microsoft",
        "Productivity",
        ("microsoft office", "office 365", "sharepoint server", "microsoft word",
         "microsoft excel", "microsoft powerpoint"),
    ),
    "Exchange Server": ("Microsoft", "Server", ("exchange server", "microsoft exchange")),
    "SQL Server": ("Microsoft", "Database", ("sql server", "mssql")),
    ".NET": ("Microsoft", "Framework", (".net framework", ".net core", "asp.net")),
    "Azure": ("Microsoft", "Cloud", ("azure",)),
    "macOS": ("Apple", "Desktop", ("macos", "mac os x", "os x")),
    "iOS": ("Apple", "Mobile", ("ios", "iphone", "ipad", "ipados")),
    "Safari": ("Apple", "Desktop", ("safari",)),
    "WebKit": ("Apple", "Framework", ("webkit",)),
    "QuickTime": ("Apple", "Desktop", ("quicktime",)),
    "Android": ("Google", "Mobile", ("android",)),
    "Chrome": ("Google", "Desktop", ("google chrome",)),
    "Chrome OS": ("Google", "Desktop", ("chrome os", "chromebook")),
    "Linux": ("Linux Community", "Desktop/Server", ("linux kernel", "the linux kernel", "linux")),
    "Ubuntu": ("Canonical", "Server", ("ubuntu",)),
    "Debian": ("Debian Project", "Server", ("debian",)),
    "Red Hat": ("Red Hat", "Server", ("red hat", "rhel")),
    "Fedora": ("Red Hat", "Desktop", ("fedora",)),
    "CentOS": ("Red Hat", "Server", ("centos",)),
    "SUSE": ("SUSE", "Server", ("suse", "opensuse")),
    "Oracle Database": ("Oracle", "Database", ("oracle database", "oracle db")),
    "MySQL": ("Oracle", "Database", ("mysql", "mariadb")),
    "Java": ("Oracle", "Framework", ("java se", "java runtime", "jre ", "jdk")),
    "WebLogic": ("Oracle", "Server", ("weblogic",)),
    "Cisco IOS": (
        "Cisco",
        "Network",
        ("cisco ios", "cisco adaptive security", "cisco nexus", "cisco asa"),
    ),
    "Adobe Acrobat": ("Adobe", "Productivity", ("acrobat", "adobe reader")),
    "Adobe Flash": ("Adobe", "Desktop", ("flash player", "adobe flash")),
    "Adobe ColdFusion": ("Adobe", "Server", ("coldfusion",)),
    "Jenkins": ("CloudBees", "DevOps", ("jenkins",)),
    "Apache HTTP Server": (
        "Apache Foundation",
        "Server",
        ("apache http server", "tomcat", "struts", "httpd"),
    ),
    "WebSphere": ("IBM", "Server", ("websphere",)),
    "DB2": ("IBM", "Database", ("db2",)),
    "VMware": ("VMware", "Virtualization", ("vmware", "vcenter", "esxi")),
    "Firefox": ("Mozilla", "Desktop", ("firefox", "thunderbird")),
    "SAP": ("SAP", "Enterprise", ("sap netweaver", "sap business", "sap basis", "sap gui")),
    "Fortinet": ("Fortinet", "Network", ("fortinet", "fortigate", "fortios")),
    "Citrix": ("Citrix", "Virtualization", ("citrix", "xenapp", "xendesktop")),
    "Atlassian": ("Atlassian", "DevOps", ("jira", "confluence", "atlassian")),
    "WordPress": ("WordPress Foundation", "Web", ("wordpress",)),
    "OpenSSL": ("OpenSSL Project", "Security", ("openssl",)),
    "Drupal": ("Drupal", "Web", ("drupal",)),
    "Joomla": ("Joomla", "Web", ("joomla",)),
    "Node.js": ("OpenJS", "Framework", ("node.js", "nodejs")),
    "PostgreSQL": ("PostgreSQL", "Database", ("postgresql", "postgres")),
    "nginx": ("F5", "Server", ("nginx",)),
    "Docker": ("Docker", "DevOps", ("docker",)),
    "Kubernetes": ("CNCF", "DevOps", ("kubernetes",)),
    "OpenSSH": ("OpenBSD", "Security", ("openssh",)),
    "PuTTY": ("PuTTY", "Desktop", ("putty",)),
    "MediaWiki": ("Wikimedia", "Web", ("mediawiki",)),
    "Piwik": ("Matomo", "Web", ("piwik", "matomo")),
    "libpng": ("libpng", "Library", ("libpng",)),
    "SQLite": ("SQLite", "Database", ("sqlite",)),
}

# A second vendor scoring at least this share of the winner means the summary
# describes a shared flaw, not a passing mention.
MULTI_VENDOR_RATIO = 0.6

_CVE_PATTERNS = [
    (
        product,
        vendor,
        family,
        [(token, re.compile(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])")) for token in tokens],
    )
    for product, (vendor, family, tokens) in CVE_PRODUCTS.items()
]

for _product, (_vendor, _family, _tokens) in CVE_PRODUCTS.items():
    PRODUCT_FAMILY_MAP.setdefault(_product, _family)
    VENDOR_MAP.setdefault(_product, _vendor)

REQUIRED_SOURCES = (
    "os_worldwide.csv",
    "os_combined-ww-monthly-202502-202602.csv",
    "Resource_utilization.csv",
    "cve.csv",
)

SURVEY_NAMES = ("survey_results_public.csv", "survey.csv")


class SourceMissing(RuntimeError):
    """Raised when the demo's raw inputs are not present in the source directory."""


def normalize_null(value):
    if value is None:
        return None
    cleaned = value.strip()
    if cleaned.lower() in NULL_LIKE:
        return None
    return cleaned


def safe_float(value):
    normalized = normalize_null(value)
    if normalized is None:
        return None
    try:
        return float(normalized)
    except ValueError:
        return None


def clean_percentage(value):
    numeric = safe_float(value)
    if numeric is None:
        return None, "missing_value"
    if numeric < 0:
        return 0.0, "clipped_to_zero"
    if numeric > 100:
        return 100.0, "clipped_to_hundred"
    return numeric, "valid"


def normalize_product(name):
    token = name.strip()
    token = SURVEY_OS_MAP.get(token, token)
    if token == "OS X":
        return "macOS"
    if token == "ChromeOS":
        return "Chrome OS"
    return token


def detect_cve_product(summary):
    """Match a CVE summary to one product, or to None when nothing matches.

    The longest token wins, so "apache http server" beats a passing mention of
    "windows". A second vendor within 60 % of the top score means the summary
    genuinely covers several products and becomes "Multi-platform"; no match
    returns None so the caller buckets those rows as unclassified instead of
    inventing a product.
    """
    if not summary:
        return None
    lowered = summary.lower()
    best_by_vendor: dict[str, tuple[int, str]] = {}
    for product, vendor, _family, patterns in _CVE_PATTERNS:
        hits = [len(token) for token, regex in patterns if regex.search(lowered)]
        if not hits:
            continue
        score = max(hits)
        current = best_by_vendor.get(vendor)
        if current is None or score > current[0]:
            best_by_vendor[vendor] = (score, product)
    if not best_by_vendor:
        return None
    ranked = sorted(best_by_vendor.values(), reverse=True)
    top_score, top_product = ranked[0]
    if len(ranked) > 1 and ranked[1][0] >= top_score * MULTI_VENDOR_RATIO:
        return "Multi-platform"
    return top_product


def _row(
    observation_date,
    product_name,
    client_name,
    client_segment,
    region_name,
    source_name,
    metric_name,
    metric_unit,
    metric_value,
    observation_type,
    quality_flag,
    source_file,
    raw_record_count,
):
    normalized = normalize_product(product_name)
    return {
        "observation_date": observation_date,
        "product_name": normalized,
        "product_family": PRODUCT_FAMILY_MAP.get(normalized, "Other"),
        "client_name": client_name,
        "client_segment": client_segment,
        "region_name": region_name,
        "vendor_name": VENDOR_MAP.get(normalized, "Unknown Vendor"),
        "source_name": source_name,
        "metric_name": metric_name,
        "metric_unit": metric_unit,
        "metric_value": f"{metric_value:.4f}",
        "observation_type": observation_type,
        "quality_flag": quality_flag,
        "source_file": source_file,
        "raw_record_count": raw_record_count,
    }


def _process_statcounter(path, source_name, client_name, client_segment):
    aggregates = defaultdict(float)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = [c for c in reader.fieldnames or [] if c != "Date"]
        for record in reader:
            snapshot = datetime.strptime(record["Date"].strip(), "%Y-%m").strftime("%Y-%m-01")
            for column in columns:
                value = safe_float(record.get(column))
                if value is None or value == 0:
                    continue
                aggregates[(snapshot, normalize_product(column))] += value
    return [
        _row(
            observation_date=when,
            product_name=product,
            client_name=client_name,
            client_segment=client_segment,
            region_name="Worldwide",
            source_name=source_name,
            metric_name="market_share_pct",
            metric_unit="percent",
            metric_value=value,
            observation_type="historical_snapshot",
            quality_flag="standardized_headers",
            source_file=path.name,
            raw_record_count=1,
        )
        for (when, product), value in sorted(aggregates.items())
    ]


def _process_resource(path):
    metric_map = {
        "cpu_utilization": "cpu_utilization_pct",
        "memory_usage": "memory_usage_pct",
        "storage_usage": "storage_usage_pct",
        "workload": "workload_pct",
        "Resource Allocation": "resource_allocation_pct",
    }
    aggregates = defaultdict(lambda: {"sum": 0.0, "count": 0, "clipped": 0})
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for record in csv.DictReader(handle):
            snapshot = datetime.strptime(
                record["timestamp"].strip(), "%Y-%m-%d %H:%M:%S"
            ).strftime("%Y-%m-%d")
            for raw_metric, final_metric in metric_map.items():
                cleaned, flag = clean_percentage(record.get(raw_metric))
                if cleaned is None:
                    continue
                bucket = aggregates[(snapshot, final_metric)]
                bucket["sum"] += cleaned
                bucket["count"] += 1
                if flag != "valid":
                    bucket["clipped"] += 1
    rows = []
    for (when, metric), stats in sorted(aggregates.items()):
        count = int(stats["count"])
        rows.append(
            _row(
                observation_date=when,
                product_name="Infrastructure Resource Pool",
                client_name="Dataforge Internal Operations",
                client_segment="Operational Monitoring",
                region_name="Unknown",
                source_name="Resource Utilization",
                metric_name=metric,
                metric_unit="percent",
                metric_value=float(stats["sum"]) / count,
                observation_type="operational_snapshot",
                quality_flag=(
                    "contains_clipped_percentages" if int(stats["clipped"]) else "standardized"
                ),
                source_file=path.name,
                raw_record_count=count,
            )
        )
    return rows


def _process_cve(path):
    aggregates = defaultdict(
        lambda: {"count": 0, "cvss_sum": 0.0, "critical": 0, "classified": 0}
    )
    totals = {"all": 0, "classified": 0}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for record in csv.DictReader(handle):
            when = datetime.strptime(
                record["pub_date"].strip(), "%Y-%m-%d %H:%M:%S"
            ).strftime("%Y-%m-01")
            product = detect_cve_product(record.get("summary", ""))
            totals["all"] += 1
            if product is not None:
                totals["classified"] += 1
            bucket = aggregates[(when, product or UNCLASSIFIED)]
            bucket["count"] += 1
            if product is not None:
                bucket["classified"] += 1
            cvss = safe_float(record.get("cvss")) or 0.0
            bucket["cvss_sum"] += cvss
            if cvss >= 9.0:
                bucket["critical"] += 1
    rows = []
    for (when, product), stats in sorted(aggregates.items()):
        count = int(stats["count"])
        quality = "standardized"
        if product == UNCLASSIFIED:
            quality = "unmapped_summary"
        elif product == "Multi-platform":
            quality = "multiple_os_mentions"
        base = {
            "observation_date": when,
            "product_name": product,
            "client_name": "Dataforge Security Operations",
            "client_segment": "Security Monitoring",
            "region_name": "Worldwide",
            "source_name": "NIST CVE",
            "observation_type": "security_snapshot",
            "quality_flag": quality,
            "source_file": path.name,
            "raw_record_count": count,
        }
        rows.append(
            _row(metric_name="vulnerability_count", metric_unit="count", metric_value=count, **base)
        )
        rows.append(
            _row(
                metric_name="average_cvss",
                metric_unit="score",
                metric_value=float(stats["cvss_sum"]) / count if count else 0.0,
                **base,
            )
        )
        rows.append(
            _row(
                metric_name="critical_vulnerability_count",
                metric_unit="count",
                metric_value=int(stats["critical"]),
                **base,
            )
        )
        rows.append(
            _row(
                metric_name="classified_vulnerability_count",
                metric_unit="count",
                metric_value=int(stats["classified"]),
                **base,
            )
        )
    rows.append(
        _row(
            observation_date="2025-01-01",
            product_name="All Products",
            client_name="Dataforge Security Operations",
            client_segment="Security Monitoring",
            region_name="Worldwide",
            source_name="NIST CVE",
            metric_name="cve_classification_coverage_pct",
            metric_unit="percent",
            metric_value=100.0 * totals["classified"] / totals["all"] if totals["all"] else 0.0,
            observation_type="coverage_summary",
            quality_flag="aggregate",
            source_file=path.name,
            raw_record_count=totals["all"],
        )
    )
    return rows


def _process_survey(path):
    aggregates = defaultdict(int)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for record in csv.DictReader(handle):
            country = normalize_null(record.get("Country")) or "Unknown"
            industry = normalize_null(record.get("Industry"))
            org_size = normalize_null(record.get("OrgSize"))
            client = f"{industry or 'Unknown Industry'} | {org_size or 'Unknown Size'}"
            for raw_col, metric in (
                ("OpSysProfessional use", "professional_user_count"),
                ("OpSysPersonal use", "personal_user_count"),
            ):
                raw_value = record.get(raw_col) or ""
                for token in (t.strip() for t in raw_value.split(";") if t.strip()):
                    product = normalize_product(token)
                    if product == "NA":
                        continue
                    aggregates[("2025-01-01", product, country, metric, client)] += 1
    return [
        _row(
            observation_date=when,
            product_name=product,
            client_name=client,
            client_segment="Developer Survey",
            region_name=country,
            source_name="Stack Overflow Survey 2025",
            metric_name=metric,
            metric_unit="count",
            metric_value=count,
            observation_type="survey_snapshot",
            quality_flag="survey_date_assigned",
            source_file=path.name,
            raw_record_count=count,
        )
        for (when, product, country, metric, client), count in sorted(aggregates.items())
    ]


def build_current_snapshot(rows):
    latest = {}
    for row in rows:
        key = tuple(
            row[c]
            for c in (
                "product_name",
                "client_name",
                "client_segment",
                "region_name",
                "vendor_name",
                "source_name",
                "metric_name",
                "metric_unit",
                "observation_type",
            )
        )
        current = latest.get(key)
        if current is None or row["observation_date"] > current["observation_date"]:
            latest[key] = row
    return sorted(latest.values(), key=lambda r: tuple(r[c] for c in STAGING_COLUMNS))


def build_dimensions(history_rows):
    dim_time, dim_product, dim_client = {}, {}, {}
    dim_region, dim_vendor, dim_source, dim_metric = {}, {}, {}, {}
    for row in history_rows:
        when = row["observation_date"]
        year, month, day = when.split("-")
        dim_time[when] = {
            "time_key": when,
            "calendar_year": year,
            "calendar_quarter": ((int(month) - 1) // 3) + 1,
            "calendar_month": month,
            "calendar_day": day,
            "month_name": datetime.strptime(when, "%Y-%m-%d").strftime("%B"),
        }
        dim_product[(row["product_name"], row["product_family"])] = {
            "product_key": f"{row['product_name']}|{row['product_family']}",
            "product_name": row["product_name"],
            "product_family": row["product_family"],
        }
        dim_client[(row["client_name"], row["client_segment"])] = {
            "client_key": f"{row['client_name']}|{row['client_segment']}",
            "client_name": row["client_name"],
            "client_segment": row["client_segment"],
        }
        dim_region[row["region_name"]] = {
            "region_key": row["region_name"],
            "region_name": row["region_name"],
        }
        dim_vendor[row["vendor_name"]] = {
            "vendor_key": row["vendor_name"],
            "vendor_name": row["vendor_name"],
        }
        dim_source[row["source_name"]] = {
            "source_key": row["source_name"],
            "source_name": row["source_name"],
        }
        dim_metric[(row["metric_name"], row["metric_unit"], row["observation_type"])] = {
            "metric_key": f"{row['metric_name']}|{row['metric_unit']}|{row['observation_type']}",
            "metric_name": row["metric_name"],
            "metric_unit": row["metric_unit"],
            "observation_type": row["observation_type"],
        }
    return {
        "dim_time": sorted(dim_time.values(), key=lambda r: r["time_key"]),
        "dim_product": sorted(dim_product.values(), key=lambda r: r["product_key"]),
        "dim_client": sorted(dim_client.values(), key=lambda r: r["client_key"]),
        "dim_region": sorted(dim_region.values(), key=lambda r: r["region_key"]),
        "dim_vendor": sorted(dim_vendor.values(), key=lambda r: r["vendor_key"]),
        "dim_source": sorted(dim_source.values(), key=lambda r: r["source_key"]),
        "dim_metric": sorted(dim_metric.values(), key=lambda r: r["metric_key"]),
    }


def build_facts(history_rows, current_rows):
    def make(row):
        product_key = f"{row['product_name']}|{row['product_family']}"
        client_key = f"{row['client_name']}|{row['client_segment']}"
        metric_key = f"{row['metric_name']}|{row['metric_unit']}|{row['observation_type']}"
        return {
            "time_key": row["observation_date"],
            "product_key": product_key,
            "client_key": client_key,
            "region_key": row["region_name"],
            "vendor_key": row["vendor_name"],
            "source_key": row["source_name"],
            "metric_key": metric_key,
            "metric_value": row["metric_value"],
            "quality_flag": row["quality_flag"],
            "source_file": row["source_file"],
            "raw_record_count": row["raw_record_count"],
        }

    facts_history = [make(r) for r in history_rows]
    facts_current = [make(r) for r in current_rows]
    return facts_history, facts_current


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


LFS_MAGIC = b"version https://git-lfs.github.com/spec"


def check_sources(source_dir: Path) -> None:
    missing = [name for name in REQUIRED_SOURCES if not (source_dir / name).is_file()]
    if missing:
        raise SourceMissing(
            "faltan ficheros de origen en "
            f"{source_dir}: {', '.join(missing)}\n"
            "Descarga los CSV con scripts/fetch_sources.py o usa otra demo."
        )
    pointers = []
    for name in (*REQUIRED_SOURCES, survey_file(source_dir).name):
        with (source_dir / name).open("rb") as handle:
            if handle.read(len(LFS_MAGIC)) == LFS_MAGIC:
                pointers.append(name)
    if pointers:
        raise SourceMissing(
            "los siguientes ficheros son punteros de Git LFS, no datos: "
            f"{', '.join(pointers)}\n"
            "Ejecuta scripts/fetch_sources.py --demo it-infrastructure o git lfs pull."
        )


def survey_file(source_dir: Path) -> Path:
    for name in SURVEY_NAMES:
        candidate = source_dir / name
        if candidate.is_file():
            return candidate
    raise SourceMissing(
        f"falta la encuesta en {source_dir}: se esperaba {' o '.join(SURVEY_NAMES)}"
    )


def generate(outdir: Path, source_dir: Path | None, seed: int = 0) -> dict:
    if source_dir is None:
        raise SourceMissing("la demo it-infrastructure necesita un directorio de origen")
    source_dir = Path(source_dir)
    check_sources(source_dir)
    outdir = Path(outdir)
    clean_dir = outdir / "clean"
    clean_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    historical = _process_statcounter(
        source_dir / "os_worldwide.csv",
        "StatCounter Worldwide Historical",
        "Global Market",
        "External Benchmark",
    )
    write_csv(clean_dir / "statcounter_historical_clean.csv", historical)
    rows += historical

    recent = _process_statcounter(
        source_dir / "os_combined-ww-monthly-202502-202602.csv",
        "StatCounter Worldwide Recent",
        "Global Market",
        "External Benchmark",
    )
    write_csv(clean_dir / "statcounter_recent_clean.csv", recent)
    rows += recent

    resource = _process_resource(source_dir / "Resource_utilization.csv")
    write_csv(clean_dir / "resource_utilization_clean.csv", resource)
    rows += resource

    cve = _process_cve(source_dir / "cve.csv")
    write_csv(clean_dir / "cve_security_clean.csv", cve)
    rows += cve

    survey = _process_survey(survey_file(source_dir))
    write_csv(clean_dir / "survey_os_adoption_clean.csv", survey)
    rows += survey

    history = sorted(rows, key=lambda r: tuple(r[c] for c in STAGING_COLUMNS))
    current = build_current_snapshot(history)
    dimensions = build_dimensions(history)
    facts_history, facts_current = build_facts(history, current)

    write_csv(outdir / "stg_unified_os_analytics.csv", history)
    for name, dim_rows in dimensions.items():
        write_csv(outdir / f"{name}.csv", dim_rows)
    write_csv(outdir / "fact_analytics_history.csv", facts_history)
    write_csv(outdir / "fact_analytics_current.csv", facts_current)

    return {
        "rows": len(history) + len(current),
        "history_rows": len(history),
        "current_rows": len(current),
        "tables": [
            "stg_unified_os_analytics",
            *dimensions.keys(),
            "fact_analytics_history",
            "fact_analytics_current",
        ],
    }
