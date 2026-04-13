import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ============================================================
# Rutas
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIR = BASE_DIR / "source"
DATASET_DIR = BASE_DIR / "dataset"
CLEAN_DIR = DATASET_DIR / "source"

csv.field_size_limit(10_000_000)

NULL_LIKE = {"", "na", "n/a", "null", "none"}

FINAL_COLUMNS = [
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

# ============================================================
# Mapeos de normalizacion
# ============================================================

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
    "Infrastructure Resource Pool": "InfraCore",
}

CVE_KEYWORDS = {
    "Windows": ("windows",),
    "Linux": ("linux", "ubuntu", "debian", "red hat", "fedora", "centos", "suse"),
    "Android": ("android",),
    "iOS": ("ios", "iphone", "ipad", "ipados"),
    "macOS": ("macos", "mac os", "os x"),
    "Chrome OS": ("chrome os", "chromebook"),
}

# ============================================================
# Utilidades
# ============================================================

def normalize_null(value):
    if value is None:
        return None
    cleaned = value.strip()
    if cleaned.lower() in NULL_LIKE:
        return None
    return cleaned


def parse_month(value):
    return datetime.strptime(value.strip(), "%Y-%m").strftime("%Y-%m-01")


def parse_timestamp_to_date(value):
    return datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d")


def parse_cve_month(value):
    return datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-01")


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


def product_family(name):
    return PRODUCT_FAMILY_MAP.get(name, "Other")


def vendor_name(name):
    return VENDOR_MAP.get(name, "Unknown Vendor")


def detect_cve_product(summary):
    lowered = summary.lower()
    matches = []
    for product, keywords in CVE_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            matches.append(product)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        return "Multi-platform"
    return "Unknown"


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def build_row(
    observation_date, product_name, client_name, client_segment,
    region_name, source_name, metric_name, metric_unit, metric_value,
    observation_type, quality_flag, source_file, raw_record_count,
):
    normalized = normalize_product(product_name)
    return {
        "observation_date": observation_date,
        "product_name": normalized,
        "product_family": product_family(normalized),
        "client_name": client_name,
        "client_segment": client_segment,
        "region_name": region_name,
        "vendor_name": vendor_name(normalized),
        "source_name": source_name,
        "metric_name": metric_name,
        "metric_unit": metric_unit,
        "metric_value": f"{metric_value:.4f}",
        "observation_type": observation_type,
        "quality_flag": quality_flag,
        "source_file": source_file,
        "raw_record_count": raw_record_count,
    }

# ============================================================
# Procesamiento por fuente
# ============================================================

def process_statcounter(file_name, source_name, client_name, client_segment):
    path = SOURCE_DIR / file_name
    aggregates = defaultdict(float)

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = [col for col in reader.fieldnames or [] if col != "Date"]
        for row in reader:
            snapshot_date = parse_month(row["Date"])
            for col in columns:
                value = safe_float(row.get(col))
                if value is None or value == 0:
                    continue
                product = normalize_product(col)
                aggregates[(snapshot_date, product)] += value

    return [
        build_row(
            observation_date=date,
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
            source_file=file_name,
            raw_record_count=1,
        )
        for (date, product), value in sorted(aggregates.items())
    ]


def process_resource_utilization():
    path = SOURCE_DIR / "Resource_utilization.csv"
    metric_map = {
        "cpu_utilization": "cpu_utilization_pct",
        "memory_usage": "memory_usage_pct",
        "storage_usage": "storage_usage_pct",
        "workload": "workload_pct",
        "Resource Allocation": "resource_allocation_pct",
    }
    aggregates = defaultdict(lambda: {"sum": 0.0, "count": 0, "clipped": 0})

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            snapshot_date = parse_timestamp_to_date(row["timestamp"])
            for raw_metric, final_metric in metric_map.items():
                cleaned, flag = clean_percentage(row.get(raw_metric))
                if cleaned is None:
                    continue
                bucket = aggregates[(snapshot_date, final_metric)]
                bucket["sum"] += cleaned
                bucket["count"] += 1
                if flag != "valid":
                    bucket["clipped"] += 1

    rows = []
    for (snapshot_date, metric), stats in sorted(aggregates.items()):
        count = int(stats["count"])
        average = float(stats["sum"]) / count
        flag = "contains_clipped_percentages" if int(stats["clipped"]) > 0 else "standardized"
        rows.append(
            build_row(
                observation_date=snapshot_date,
                product_name="Infrastructure Resource Pool",
                client_name="InfraCore Internal Operations",
                client_segment="Operational Monitoring",
                region_name="Unknown",
                source_name="Resource Utilization",
                metric_name=metric,
                metric_unit="percent",
                metric_value=average,
                observation_type="operational_snapshot",
                quality_flag=flag,
                source_file="Resource_utilization.csv",
                raw_record_count=count,
            )
        )
    return rows


def process_cve():
    path = SOURCE_DIR / "cve.csv"
    aggregates = defaultdict(lambda: {"count": 0, "cvss_sum": 0.0, "critical": 0})

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            snapshot_date = parse_cve_month(row["pub_date"])
            product = detect_cve_product(row.get("summary", ""))
            cvss = safe_float(row.get("cvss")) or 0.0
            bucket = aggregates[(snapshot_date, product)]
            bucket["count"] += 1
            bucket["cvss_sum"] += cvss
            if cvss >= 9.0:
                bucket["critical"] += 1

    rows = []
    for (snapshot_date, product), stats in sorted(aggregates.items()):
        count = int(stats["count"])
        avg_cvss = float(stats["cvss_sum"]) / count if count else 0.0
        quality = "standardized"
        if product == "Unknown":
            quality = "unmapped_summary"
        elif product == "Multi-platform":
            quality = "multiple_os_mentions"

        base = {
            "observation_date": snapshot_date,
            "product_name": product,
            "client_name": "InfraCore Security Operations",
            "client_segment": "Security Monitoring",
            "region_name": "Worldwide",
            "source_name": "NIST CVE",
            "observation_type": "security_snapshot",
            "quality_flag": quality,
            "source_file": "cve.csv",
            "raw_record_count": count,
        }
        rows.append(build_row(metric_name="vulnerability_count", metric_unit="count", metric_value=count, **base))
        rows.append(build_row(metric_name="average_cvss", metric_unit="score", metric_value=avg_cvss, **base))
        rows.append(build_row(metric_name="critical_vulnerability_count", metric_unit="count", metric_value=int(stats["critical"]), **base))

    return rows


def process_survey():
    path = SOURCE_DIR / "survey_results_public.csv"
    aggregates = defaultdict(int)

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            survey_date = "2025-01-01"
            country = normalize_null(row.get("Country")) or "Unknown"
            industry = normalize_null(row.get("Industry"))
            org_size = normalize_null(row.get("OrgSize"))
            client = f"{industry or 'Unknown Industry'} | {org_size or 'Unknown Size'}"

            for raw_col, metric in (
                ("OpSysProfessional use", "professional_user_count"),
                ("OpSysPersonal use", "personal_user_count"),
            ):
                raw_value = row.get(raw_col) or ""
                for token in [t.strip() for t in raw_value.split(";") if t.strip()]:
                    product = normalize_product(token)
                    if product == "NA":
                        continue
                    aggregates[(survey_date, product, country, metric, client)] += 1

    return [
        build_row(
            observation_date=date,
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
            source_file="survey_results_public.csv",
            raw_record_count=count,
        )
        for (date, product, country, metric, client), count in sorted(aggregates.items())
    ]

# ============================================================
# Consolidacion
# ============================================================

def build_current_snapshot(rows):
    latest = {}
    for row in rows:
        key = (
            row["product_name"], row["client_name"], row["client_segment"],
            row["region_name"], row["vendor_name"], row["source_name"],
            row["metric_name"], row["metric_unit"], row["observation_type"],
        )
        current = latest.get(key)
        if current is None or row["observation_date"] > current["observation_date"]:
            latest[key] = row
    return sorted(latest.values(), key=lambda r: tuple(r[c] for c in FINAL_COLUMNS))


def build_dimensions(history_rows):
    dim_time = {}
    dim_product = {}
    dim_client = {}
    dim_region = {}
    dim_vendor = {}
    dim_source = {}
    dim_metric = {}

    for row in history_rows:
        date = row["observation_date"]
        year, month, day = date.split("-")
        quarter = ((int(month) - 1) // 3) + 1

        month_name = datetime.strptime(date, "%Y-%m-%d").strftime("%B")
        dim_time[date] = {
            "observation_date": date,
            "year": year,
            "quarter": quarter,
            "month": month,
            "day": day,
            "month_name": month_name,
        }
        dim_product[(row["product_name"], row["product_family"])] = {
            "product_name": row["product_name"],
            "product_family": row["product_family"],
        }
        dim_client[(row["client_name"], row["client_segment"])] = {
            "client_name": row["client_name"],
            "client_segment": row["client_segment"],
        }
        dim_region[row["region_name"]] = {"region_name": row["region_name"]}
        dim_vendor[row["vendor_name"]] = {"vendor_name": row["vendor_name"]}
        dim_source[row["source_name"]] = {"source_name": row["source_name"]}
        dim_metric[(row["metric_name"], row["metric_unit"], row["observation_type"])] = {
            "metric_name": row["metric_name"],
            "metric_unit": row["metric_unit"],
            "observation_type": row["observation_type"],
        }

    return {
        "dim_tiempo.csv": sorted(dim_time.values(), key=lambda r: r["observation_date"]),
        "dim_producto.csv": sorted(dim_product.values(), key=lambda r: (r["product_name"], r["product_family"])),
        "dim_cliente.csv": sorted(dim_client.values(), key=lambda r: (r["client_name"], r["client_segment"])),
        "dim_region.csv": sorted(dim_region.values(), key=lambda r: r["region_name"]),
        "dim_proveedor.csv": sorted(dim_vendor.values(), key=lambda r: r["vendor_name"]),
        "dim_fuente.csv": sorted(dim_source.values(), key=lambda r: r["source_name"]),
        "dim_metrica.csv": sorted(dim_metric.values(), key=lambda r: (r["metric_name"], r["metric_unit"], r["observation_type"])),
    }


def write_dimensions(dimensions):
    for file_name, rows in dimensions.items():
        if not rows:
            continue
        write_csv(DATASET_DIR / file_name, rows, list(rows[0].keys()))

# ============================================================
# Ejecucion
# ============================================================

def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)

    all_rows = []

    statcounter_hist = process_statcounter(
        file_name="os_worldwide.csv",
        source_name="StatCounter Worldwide Historical",
        client_name="Global Market",
        client_segment="External Benchmark",
    )
    write_csv(CLEAN_DIR / "statcounter_historical_clean.csv", statcounter_hist, FINAL_COLUMNS)
    all_rows.extend(statcounter_hist)

    statcounter_recent = process_statcounter(
        file_name="os_combined-ww-monthly-202502-202602.csv",
        source_name="StatCounter Worldwide Recent",
        client_name="Global Market",
        client_segment="External Benchmark",
    )
    write_csv(CLEAN_DIR / "statcounter_recent_clean.csv", statcounter_recent, FINAL_COLUMNS)
    all_rows.extend(statcounter_recent)

    resource = process_resource_utilization()
    write_csv(CLEAN_DIR / "resource_utilization_clean.csv", resource, FINAL_COLUMNS)
    all_rows.extend(resource)

    cve = process_cve()
    write_csv(CLEAN_DIR / "cve_security_clean.csv", cve, FINAL_COLUMNS)
    all_rows.extend(cve)

    survey = process_survey()
    write_csv(CLEAN_DIR / "survey_os_adoption_clean.csv", survey, FINAL_COLUMNS)
    all_rows.extend(survey)

    history = sorted(all_rows, key=lambda r: tuple(r[c] for c in FINAL_COLUMNS))
    current = build_current_snapshot(history)
    dimensions = build_dimensions(history)

    write_csv(DATASET_DIR / "unified_os_analytics_history.csv", history, FINAL_COLUMNS)
    write_csv(DATASET_DIR / "unified_os_analytics_current.csv", current, FINAL_COLUMNS)
    write_dimensions(dimensions)

    print("Datasets generados correctamente.")
    print(f"  Historico: {len(history)} filas")
    print(f"  Actual:    {len(current)} filas")


if __name__ == "__main__":
    main()
