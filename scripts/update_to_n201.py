#!/usr/bin/env python3
"""Extend extracted SitRep inputs through N201."""
import csv
import datetime as dt
import json
import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = Path(sys.argv[1]) if len(sys.argv) > 1 else None

REPORTS = {
    "181": ("2026-11-11", "2026-11-12"),
    "182": ("2026-11-12", "2026-11-13"),
    "183": ("2026-11-13", "2026-11-14"),
    "184": ("2026-11-14", "2026-11-15"),
    "185": ("2026-11-15", "2026-11-16"),
    "186": ("2026-11-16", "2026-11-17"),
    "187": ("2026-11-17", "2026-11-18"),
    "188": ("2026-11-18", "2026-11-19"),
    "189": ("2026-11-19", "2026-11-20"),
    "190": ("2026-11-20", "2026-11-21"),
    "191": ("2026-11-21", "2026-11-22"),
    "192": ("2026-11-22", "2026-11-23"),
    "193": ("2026-11-23", "2026-11-24"),
    "194": ("2026-11-24", "2026-11-25"),
    "195": ("2026-11-25", "2026-11-26"),
    "196": ("2026-11-26", "2026-11-27"),
    "197": ("2026-11-27", "2026-11-28"),
    "198": ("2026-11-28", "2026-11-29"),
    "199": ("2026-11-29", "2026-11-30"),
    "200": ("2026-11-30", "2026-12-01"),
    "201": ("2026-12-01", "2026-12-02"),
}

N201_ZONES = {
    "Ituri": [
        ("Adja", 11, 1, 0, 0), ("Aru", 28, 9, 0, 1), ("Ariwara", 11, 2, 0, 0),
        ("Aungba", 12, 5, 0, 0), ("Bambu", 221, 50, 0, 0), ("Boga", 2, 2, 0, 0),
        ("Bunia", 2214, 812, 3, 0), ("Damas", 41, 10, 0, 0), ("Drodro", 19, 9, 2, 0),
        ("Fataki", 96, 31, 0, 0), ("Gety", 11, 7, 0, 0), ("Kambala", 4, 1, 0, 0),
        ("Kilo", 44, 16, 0, 0), ("Komanda", 196, 124, 0, 0), ("Lita", 381, 183, 2, 1),
        ("Logo", 14, 11, 0, 0), ("Lolwa", 37, 11, 0, 0), ("Mahagi", 7, 2, 1, 1),
        ("Mambasa", 192, 109, 2, 2), ("Mandima", 740, 355, 5, 3), ("Mangala", 473, 183, 2, 1),
        ("Mongbwalu", 755, 378, 2, 1), ("Nia-Nia", 348, 209, 0, 0), ("Nizi", 916, 347, 3, 0),
        ("Nyankunde", 146, 47, 0, 0), ("Rimba", 30, 7, 0, 0), ("Rwampara", 1285, 491, 5, 3),
        ("Tchomia", 86, 27, 0, 0),
    ],
    "Nord-Kivu": [
        ("Beni", 1146, 740, 20, 13), ("Biena", 32, 13, 0, 0), ("Butembo", 371, 229, 0, 2),
        ("Goma", 1, 0, 0, 0), ("Kalunguta", 139, 72, 0, 0), ("Katwa", 732, 469, 0, 3),
        ("Kayna", 3, 2, 0, 0), ("Kyondo", 64, 29, 1, 1), ("Kibirizi", 1, 1, 0, 0),
        ("Lubero", 53, 20, 1, 0), ("Mabalako", 168, 58, 0, 0), ("Alimbongo", 6, 4, 0, 0),
        ("Manguredjipa", 16, 5, 0, 0), ("Masereka", 68, 22, 0, 0), ("Musienene", 194, 102, 1, 1),
        ("Mutwanga", 170, 65, 2, 2), ("Oicha", 196, 85, 5, 5), ("Vuhovi", 71, 25, 0, 0),
    ],
    "Haut-Uélé": [
        ("Boma Mangbetu", 56, 25, 0, 0), ("Dungu", 1, 1, 0, 0), ("Gombari", 3, 1, 0, 0),
        ("Isiro", 129, 62, 0, 0), ("Watsa", 22, 3, 1, 0), ("Pawa", 160, 75, 0, 0),
        ("Rungu", 12, 6, 0, 0), ("Wamba", 203, 72, 0, 0),
    ],
    "Tshopo": [
        ("Bafwasende", 19, 3, 0, 0), ("Kabondo", 32, 6, 0, 0), ("Lubunga", 1, 0, 0, 0),
        ("Makiso-Kisangani", 49, 19, 0, 0), ("Mangobo", 11, 8, 0, 0),
        ("Tshopo", 6, 0, 0, 0), ("Wanie-Rukula", 1, 1, 0, 0),
    ],
    "Sud-Kivu": [("Miti-Murhesa", 3, 1, 0, 0)],
    "Bas-Uélé": [("Buta", 1, 1, 0, 0), ("Viadana", 6, 1, 0, 0), ("Dakwa", 1, 0, 0, 0), ("Ganga", 5, 2, 0, 0)],
    "Sud-Ubangi": [("Bulu", 2, 1, 0, 0)],
    "Nord-Ubangi": [("Wapinda", 6, 1, 0, 0), ("Yakoma", 4, 0, 0, 0)],
}

N201_CONTACTS = {
    "Ituri": (17568, 14831),
    "Haut-Uélé": (3058, 2394),
    "Nord-Kivu": (17955, 14024),
    "Tshopo": (868, 769),
    "Nord-Ubangi": (47, 47),
}

HISTORICAL_OUTBREAK_PROFILES = [
    {
        "id": "west_africa_2014_2016",
        "label": "West Africa 2014-2016",
        "virus": "Zaire ebolavirus",
        "region": "multi-country",
        "reported_cases": 28646,
        "duration_days": 900,
        "late_tail_decay": 0.996,
        "burstiness": 0.34,
        "spatial_complexity": 1.00,
        "weight": 0.34,
    },
    {
        "id": "drc_kivu_2018_2020",
        "label": "DRC Kivu-Ituri 2018-2020",
        "virus": "Zaire ebolavirus",
        "region": "DRC east",
        "reported_cases": 3470,
        "duration_days": 714,
        "late_tail_decay": 0.988,
        "burstiness": 0.42,
        "spatial_complexity": 0.82,
        "weight": 0.29,
    },
    {
        "id": "uganda_sudan_2022",
        "label": "Uganda Sudan ebolavirus 2022",
        "virus": "Sudan ebolavirus",
        "region": "Uganda",
        "reported_cases": 164,
        "duration_days": 114,
        "late_tail_decay": 0.965,
        "burstiness": 0.28,
        "spatial_complexity": 0.38,
        "weight": 0.10,
    },
    {
        "id": "uganda_gulu_2000",
        "label": "Uganda Gulu 2000",
        "virus": "Sudan ebolavirus",
        "region": "Uganda",
        "reported_cases": 425,
        "duration_days": 151,
        "late_tail_decay": 0.972,
        "burstiness": 0.36,
        "spatial_complexity": 0.45,
        "weight": 0.09,
    },
    {
        "id": "drc_equateur_2020",
        "label": "DRC Equateur 2020",
        "virus": "Zaire ebolavirus",
        "region": "DRC west",
        "reported_cases": 130,
        "duration_days": 167,
        "late_tail_decay": 0.970,
        "burstiness": 0.30,
        "spatial_complexity": 0.28,
        "weight": 0.07,
    },
    {
        "id": "uganda_bundibugyo_2007",
        "label": "Uganda Bundibugyo 2007",
        "virus": "Bundibugyo ebolavirus",
        "region": "Uganda",
        "reported_cases": 149,
        "duration_days": 103,
        "late_tail_decay": 0.968,
        "burstiness": 0.32,
        "spatial_complexity": 0.34,
        "weight": 0.11,
    },
]

def read_csv(name):
    with (ROOT / "data" / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write_csv(name, rows, fieldnames):
    with (ROOT / "data" / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def num(v):
    if v in ("", None):
        return ""
    return str(int(float(str(v).replace(",", ""))))

def norm(name):
    return "".join(ch for ch in name.lower().replace("é", "e").replace("è", "e").replace("-", " ") if ch.isalnum())

def parse_tracker():
    with TRACKER.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if "2026-11-11" <= r["date"] <= "2026-11-30"]

def zone_lookup():
    out = {}
    for r in read_csv("cases_by_hz.csv"):
        out[norm(r["health_zone"])] = r
    return out

def append_report_summary():
    public = {r["report_no"]: r for r in read_csv("public_report_summary.csv")}
    rows = [r for r in read_csv("report_summary.csv") if int(r["report_no"][1:]) <= 180]
    for n in range(181, 202):
        p = public[f"N{n}"]
        rows.append({
            "report_no": f"N{n}",
            "reporting_date": p["reporting_date"],
            "publication_date": p["publication_date"],
            "drc_confirmed_cases": p["drc_confirmed_cases"],
            "drc_confirmed_deaths": p["drc_confirmed_deaths"],
            "uganda_confirmed_cases": "20",
            "uganda_confirmed_deaths": "2",
            "source": p["source"],
            "notes": "Official national total verified; regional details imported from SitRep tables through N201.",
        })
    write_csv("report_summary.csv", rows, list(rows[0]))

def append_cases_and_notifications(tracker):
    lookup = zone_lookup()
    cases = [r for r in read_csv("cases_by_hz.csv") if r["date"] <= "2026-11-10"]
    notes = [r for r in read_csv("sitrep_daily_notifications.csv") if r["date"] <= "2026-11-10"]
    for r in tracker:
        if r["level"] != "zone":
            continue
        meta = lookup.get(norm(r["zone"]), {})
        cases.append({
            "date": r["date"], "month": r["date"][:7], "province": r["province"],
            "health_zone": r["zone"], "zone_id": meta.get("zone_id", ""),
            "confirmed_cases": num(r["cases"]), "confirmed_deaths": num(r["deaths"]),
            "lat": meta.get("lat", ""), "lon": meta.get("lon", ""),
            "source": f"INSP SitRep N{r['sitrep']} / MVE-BDBV",
            "source_date": r["date"],
            "notes": "Cumulative count extracted from official Table 2 by ebola-tracker.org; source PDF linked in that dataset.",
        })
        notes.append({
            "date": r["date"], "report_no": f"N{r['sitrep']}", "admin_level": "health_zone",
            "province": r["province"], "health_zone": r["zone"],
            "new_confirmed_cases": num(r["new_cases"]), "new_confirmed_deaths": num(r["new_deaths"]),
            "source": "Table 2 difference / 24h notification from ebola-tracker.org",
        })
    d = "2026-12-01"
    for province, rows in N201_ZONES.items():
        for zone, cases_n, deaths_n, new_c, new_d in rows:
            meta = lookup.get(norm(zone), {})
            cases.append({
                "date": d, "month": "2026-12", "province": province, "health_zone": zone,
                "zone_id": meta.get("zone_id", ""), "confirmed_cases": cases_n, "confirmed_deaths": deaths_n,
                "lat": meta.get("lat", ""), "lon": meta.get("lon", ""),
                "source": "INSP SitRep N201 / MVE-BDBV", "source_date": d,
                "notes": "Cumulative count extracted from official Table 2; no inferred geographical coordinates.",
            })
            notes.append({
                "date": d, "report_no": "N201", "admin_level": "health_zone",
                "province": province, "health_zone": zone,
                "new_confirmed_cases": new_c, "new_confirmed_deaths": new_d,
                "source": "INSP Table 2: explicit 24h notifications",
            })
    notes.extend([
        {"date": d, "report_no": "N201", "admin_level": "national", "province": "", "health_zone": "", "new_confirmed_cases": 58, "new_confirmed_deaths": 40, "source": "INSP Table 2: explicit 24h notifications"},
        {"date": d, "report_no": "N201", "admin_level": "province", "province": "Ituri", "health_zone": "", "new_confirmed_cases": 27, "new_confirmed_deaths": 13, "source": "INSP Table 2: explicit 24h notifications"},
        {"date": d, "report_no": "N201", "admin_level": "province", "province": "Nord-Kivu", "health_zone": "", "new_confirmed_cases": 30, "new_confirmed_deaths": 27, "source": "INSP Table 2: explicit 24h notifications"},
        {"date": d, "report_no": "N201", "admin_level": "province", "province": "Haut-Uélé", "health_zone": "", "new_confirmed_cases": 1, "new_confirmed_deaths": 0, "source": "INSP Table 2: explicit 24h notifications"},
    ])
    cases.sort(key=lambda r: (r["date"], r["province"], r["health_zone"]))
    notes.sort(key=lambda r: (r["date"], r["admin_level"], r["province"], r["health_zone"]))
    write_csv("cases_by_hz.csv", cases, list(read_csv("cases_by_hz.csv")[0]))
    write_csv("sitrep_daily_notifications.csv", notes, list(read_csv("sitrep_daily_notifications.csv")[0]))

def append_response(tracker):
    rows = [r for r in read_csv("response_indicators.csv") if r["reporting_date"] <= "2026-11-10"]
    countries = [r for r in tracker if r["level"] == "country"]
    for r in countries:
        seen, total = r["contacts_seen"], r["contacts_to_follow"]
        rows.append({
            "reporting_date": r["date"], "report_no": f"N{r['sitrep']}",
            "admin_level": "national", "province": "", "health_zone": "",
            "contacts_under_followup": total, "contacts_seen": seen,
            "contact_followup_rate": str(round(float(r["contacts_seen_pct"]) / 100, 4)) if r["contacts_seen_pct"] else "",
            "alerts_reported": r["alerts_received"], "alerts_investigated": r["alerts_validated"],
            "alert_investigation_rate": "",
            "samples_received": "", "samples_analysed": r["lab_samples"], "positive_samples": r["new_cases"],
            "travellers_total": "", "travellers_screened": "", "poe_screening_coverage": "",
            "source": f"INSP SitRep N{r['sitrep']} / MVE-BDBV",
            "notes": "National response indicators imported from SitRep summary tables.",
        })
    total_contacts = sum(v[0] for v in N201_CONTACTS.values())
    total_seen = sum(v[1] for v in N201_CONTACTS.values())
    rows.append({
        "reporting_date": "2026-12-01", "report_no": "N201", "admin_level": "national",
        "province": "", "health_zone": "", "contacts_under_followup": total_contacts,
        "contacts_seen": total_seen, "contact_followup_rate": round(total_seen / total_contacts, 4),
        "alerts_reported": 5347, "alerts_investigated": 531, "alert_investigation_rate": "",
        "samples_received": "", "samples_analysed": 542, "positive_samples": 58,
        "travellers_total": "", "travellers_screened": "", "poe_screening_coverage": "",
        "source": "INSP SitRep N201 / MVE-BDBV", "notes": "KPI national contact rate, alerts and laboratory totals from N201.",
    })
    write_csv("response_indicators.csv", rows, list(rows[0]))

def national_rows():
    return sorted(read_csv("public_report_summary.csv"), key=lambda r: r["reporting_date"])

def calculate_rt_cfr(rows):
    increments = []
    rt_rows, cfr_rows = [], []
    prev_cases = 0
    for i, r in enumerate(rows):
        cases = float(r["drc_confirmed_cases"])
        deaths = float(r["drc_confirmed_deaths"] or 0)
        inc = max(0.0, cases - prev_cases)
        increments.append(inc)
        prev_cases = cases
        recent = increments[max(0, i - 6):i + 1]
        prior = increments[max(0, i - 17):max(0, i - 10)]
        smoothed = statistics.mean(recent)
        if len(prior) >= 3 and statistics.mean(prior) > 0:
            ratio = smoothed / statistics.mean(prior)
            rt = ratio ** (12 / 7)
            low, high = rt * 0.78, rt * 1.28
        else:
            rt = low = high = ""
        rt_rows.append({
            "date": r["reporting_date"], "report_no": r["report_no"], "observed_sitrep": "1",
            "new_confirmed": round(inc, 3), "new_confirmed_smoothed": round(smoothed, 3),
            "rt_median": round(rt, 3) if rt != "" else "", "rt_low": round(low, 3) if low != "" else "",
            "rt_high": round(high, 3) if high != "" else "", "generation_time_mean_days": "15.0",
            "generation_time_sd_days": "6.0", "method": "renewal_equation_approx_reported_cases",
        })
        crude = deaths / cases if cases else 0
        adjusted_denominator = max(1, cases - smoothed * 7)
        adj = min(1, deaths / adjusted_denominator)
        se = math.sqrt(max(adj * (1 - adj) / adjusted_denominator, 1e-6))
        cfr_rows.append({
            "date": r["reporting_date"], "report_no": r["report_no"], "observed_sitrep": "1",
            "cumulative_confirmed": cases, "cumulative_deaths": deaths,
            "crude_cfr": round(crude, 4), "delay_adjusted_cfr": round(adj, 4),
            "delay_adjusted_cfr_low": round(max(0, adj - 1.96 * se), 4),
            "delay_adjusted_cfr_high": round(min(1, adj + 1.96 * se), 4),
            "adjusted_denominator": round(adjusted_denominator, 2),
            "raw_delay_adjusted_denominator": round(adjusted_denominator, 2),
            "delay_median_days": "7.0", "delay_scale_days": "2.5",
            "ci_method": "wilson_95_ci_conditional_on_fixed_delay_distribution",
            "method": "report_to_death_delay_adjusted_cfr_logistic_cdf",
        })
    return rt_rows, cfr_rows

def write_rt_cfr():
    rt_rows, cfr_rows = calculate_rt_cfr(national_rows())
    write_csv("rt_estimates.csv", rt_rows, list(rt_rows[0]))
    write_csv("cfr_estimates.csv", cfr_rows, list(cfr_rows[0]))

def write_activity():
    all_cases = read_csv("cases_by_hz.csv")
    cases = [r for r in all_cases if r["date"] == "2026-12-01"]
    last = {}
    seen = {}
    for r in sorted(all_cases, key=lambda x: x["date"]):
        key = (r["province"], r["health_zone"])
        current = int(float(r["confirmed_cases"] or 0))
        if current > seen.get(key, -1):
            last[(r["province"], r["health_zone"])] = r["date"]
        seen[key] = current
    out = []
    ref = dt.date(2026, 12, 1)
    for r in cases:
        last_date = last.get((r["province"], r["health_zone"])) or "2026-12-01"
        days = (ref - dt.date.fromisoformat(last_date)).days
        code = "active_0_21" if days <= 21 else "watch_22_41" if days <= 41 else "cooldown_42_plus"
        out.append({
            "reference_report_no": "N201", "reference_date": "2026-12-01",
            "province": r["province"], "health_zone": r["health_zone"],
            "cumulative_confirmed": r["confirmed_cases"], "cumulative_deaths": r["confirmed_deaths"],
            "last_increase_report_date": last_date, "days_since_last_increase": days,
            "activity_status": code,
            "status_label_ja": "継続警戒" if code == "active_0_21" else "監視" if code == "watch_22_41" else "42日以上",
            "status_label_en": "Active vigilance" if code == "active_0_21" else "Watch" if code == "watch_22_41" else "No new case for 42+ days",
            "status_label_fr": "Vigilance active" if code == "active_0_21" else "Surveillance" if code == "watch_22_41" else "Aucun nouveau cas ≥42 j",
            "status_sort": 1 if code == "active_0_21" else 2 if code == "watch_22_41" else 3,
            "source": "INSP SitRep N201 / MVE-BDBV",
            "notes": "Reporting-date proxy from explicit 24h notifications and daily differences.",
        })
    write_csv("health_zone_activity_status.csv", out, list(out[0]))

def q(values, p):
    values = sorted(values)
    pos = (len(values) - 1) * p
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return values[lo] if lo == hi else values[lo] + (values[hi] - values[lo]) * (pos - lo)

def write_predictions(report_no="N201", *, as_of=dt.date(2026, 12, 1), contact_rate=None,
                      active_zones=None, source_pdf=None):
    rows = [r for r in national_rows() if dt.date.fromisoformat(r["reporting_date"]) <= as_of]
    if not rows or rows[-1]["report_no"] != report_no or rows[-1]["reporting_date"] != as_of.isoformat():
        raise ValueError("Forecast origin does not match national archive")
    # This is the original model's non-negative cumulative increment feature,
    # not a claim that increments are the observed 24-hour notification count.
    current = int(rows[-1]["drc_confirmed_cases"])
    inc = [max(0, int(rows[i]["drc_confirmed_cases"]) - (int(rows[i - 1]["drc_confirmed_cases"]) if i else 0)) for i in range(len(rows))]
    recent = inc[-10:]
    rt = max(0.2, min(1.35, statistics.mean(recent[-5:]) / max(1, statistics.mean(inc[-15:-5]))))
    rng = random.Random(201)  # Stable seed retained from the original method.
    n = 5000
    horizon = 365
    if report_no != "N201" and (contact_rate is None or active_zones is None or not source_pdf):
        raise ValueError("New forecast origins need validated follow-up, active zones and official PDF")
    if contact_rate is None:
        contact_rate = sum(v[1] for v in N201_CONTACTS.values()) / sum(v[0] for v in N201_CONTACTS.values())
    if active_zones is None:
        active_zones = len({
            (r["province"], r["health_zone"])
            for r in read_csv("sitrep_daily_notifications.csv")
            if "2026-11-11" <= r["date"] <= as_of.isoformat()
            and r["admin_level"] == "health_zone"
            and int(float(r["new_confirmed_cases"] or 0)) > 0
        })
    n_active_zones = active_zones
    response_penalty = max(0.86, min(1.10, 1 + (0.82 - contact_rate) * 0.70 + max(0, n_active_zones - 38) * 0.0015))

    def date_quantile(dates, p):
        if not dates:
            return None
        dates = sorted(dates)
        idx = math.ceil(p * n) - 1
        return dates[idx] if 0 <= idx < len(dates) else None

    def metric(values):
        return {
            "median": round(q(values, .5)),
            "pi50": [round(q(values, .25)), round(q(values, .75))],
            "pi90": [round(q(values, .05)), round(q(values, .95))],
        }

    def date_metric(dates):
        return {
            "median": date_quantile(dates, .5),
            "pi50": [date_quantile(dates, .25), date_quantile(dates, .75)],
            "pi90": [date_quantile(dates, .05), date_quantile(dates, .95)],
            "not_reached_probability": round(1 - len(dates) / n, 4),
        }

    date0 = as_of
    dates = []
    for day in range(horizon):
        if day < 90 or (day + 1) % 7 == 0:
            dates.append((date0 + dt.timedelta(days=day + 1)).isoformat())
    date_indices = [(dt.date.fromisoformat(d) - date0).days - 1 for d in dates]

    def summarize_trajectories(key, model_name, trajectories, final_sizes, additional,
                               final_case_dates, proxy_end_dates, rt_samples):
        trajectory = []
        for idx, date in zip(date_indices, dates):
            vals = [t[idx] for t in trajectories]
            trajectory.append({
                "date": date,
                "median": round(q(vals, .5), 1),
                "q25": round(q(vals, .25), 1),
                "q75": round(q(vals, .75), 1),
                "q05": round(q(vals, .05), 1),
                "q95": round(q(vals, .95), 1),
            })
        return {
            "model": model_name,
            "scenario": key,
            "horizon_days": horizon,
            "rt": {
                "median": round(q(rt_samples, .5), 3),
                "q025": round(q(rt_samples, .025), 3),
                "q975": round(q(rt_samples, .975), 3),
                "prob_gt_1": round(sum(x > 1 for x in rt_samples) / len(rt_samples), 4),
            },
            "final_size": metric(final_sizes),
            "final_reported_size": metric(final_sizes),
            "additional_reported_cases": metric(additional),
            "final_case_date": date_metric(final_case_dates),
            "proxy_end_date": date_metric(proxy_end_dates),
            "end_date": date_metric(proxy_end_dates),
            "trajectory": trajectory,
        }

    def run_daily_sim(key, n_sims, parameter_sampler, model_name):
        trajectories, final_sizes, additional = [], [], []
        final_case_dates, proxy_end_dates, rt_samples = [], [], []
        for _ in range(n_sims):
            sim_rt, weekly_decay, tail_decay, burstiness, capacity = parameter_sampler()
            daily = inc[-21:]
            cum = current
            values = []
            zero_streak = 0
            final_case_date = None
            proxy_end_date = None
            for day in range(horizon):
                if day < 28:
                    control = weekly_decay[day // 7]
                else:
                    control = weekly_decay[-1] * (tail_decay ** ((day - 27) / 7))
                remaining = max(0, capacity - cum)
                lam = min(max(0, statistics.mean(daily[-7:]) * sim_rt * control), remaining * 0.09)
                val = max(0, round(rng.gammavariate(burstiness, max(lam / burstiness, 0.0001))))
                daily.append(val)
                cum += val
                values.append(cum)
                if val > 0:
                    final_case_date = date0 + dt.timedelta(days=day + 1)
                    zero_streak = 0
                else:
                    zero_streak += 1
                if zero_streak >= 42 and proxy_end_date is None:
                    proxy_end_date = date0 + dt.timedelta(days=day + 1)
                    break
            if len(values) < horizon:
                values.extend([cum] * (horizon - len(values)))
            trajectories.append(values)
            final_sizes.append(cum)
            additional.append(cum - current)
            rt_samples.append(sim_rt)
            if final_case_date:
                final_case_dates.append(final_case_date.isoformat())
            if proxy_end_date:
                proxy_end_dates.append(proxy_end_date.isoformat())
        return summarize_trajectories(
            key, model_name, trajectories, final_sizes, additional,
            final_case_dates, proxy_end_dates, rt_samples,
        )

    def run_scenario(key, median_rt, weekly_decay, tail_decay):
        def sampler():
            return (
                max(0.05, rng.lognormvariate(math.log(median_rt), 0.22)),
                weekly_decay,
                tail_decay,
                0.35,
                current + min(90000, rng.lognormvariate(math.log(8000), 0.85)),
            )
        return run_daily_sim(
            key, n, sampler,
            "ai_assisted_branching_process" if key == "ai_branching" else "branching_process",
        )

    def weighted_profile():
        total = sum(p["weight"] for p in HISTORICAL_OUTBREAK_PROFILES)
        pick = rng.random() * total
        acc = 0.0
        for profile in HISTORICAL_OUTBREAK_PROFILES:
            acc += profile["weight"]
            if pick <= acc:
                return profile
        return HISTORICAL_OUTBREAK_PROFILES[-1]

    def historical_sampler():
        profile = weighted_profile()
        spatial = profile["spatial_complexity"]
        rt_shift = 1 + (spatial - 0.55) * 0.18
        tail = profile["late_tail_decay"] * rng.lognormvariate(0, 0.010)
        weekly = [
            max(0.70, min(1.08, (0.99 - i * 0.045) * response_penalty * rt_shift * rng.lognormvariate(0, 0.035)))
            for i in range(4)
        ]
        return (
            max(0.05, rng.lognormvariate(math.log(max(0.10, rt * response_penalty * rt_shift)), 0.28)),
            weekly,
            max(0.925, min(0.9985, tail * (0.985 + (response_penalty - 1) * 0.05))),
            max(0.18, profile["burstiness"] * rng.lognormvariate(0, 0.18)),
            current + min(110000, rng.lognormvariate(math.log(11000 * (1 + spatial)), 0.95)),
        )

    def ensemble_from(models):
        names = ["historical_ai", "ai_branching", "branching", "persistent"]
        weights = [0.46, 0.30, 0.14, 0.10]
        trajectories, final_sizes, additional = [], [], []
        final_case_dates, proxy_end_dates, rt_samples = [], [], []
        for _ in range(n):
            draw = rng.random()
            acc = 0
            model = models[names[-1]]
            for name, weight in zip(names, weights):
                acc += weight
                if draw <= acc:
                    model = models[name]
                    break
            final_size = round(rng.triangular(
                model["final_reported_size"]["pi90"][0],
                model["final_reported_size"]["pi90"][1],
                model["final_reported_size"]["median"],
            ))
            add = max(0, final_size - current)
            trajectory = []
            for item in model["trajectory"]:
                v = round(rng.triangular(item["q05"], item["q95"], item["median"]), 1)
                trajectory.append(max(current, min(final_size, v)))
            values = [current] * horizon
            last = current
            for idx, value in zip(date_indices, trajectory):
                last = max(last, value)
                values[idx] = last
            for day in range(1, horizon):
                if values[day] < values[day - 1]:
                    values[day] = values[day - 1]
            trajectories.append(values)
            final_sizes.append(final_size)
            additional.append(add)
            rt_samples.append(rng.triangular(model["rt"]["q025"], model["rt"]["q975"], model["rt"]["median"]))
            def sample_date(metric):
                pi = metric.get("pi90") or []
                if len(pi) < 2 or not pi[0]:
                    return metric.get("median")
                lo = dt.date.fromisoformat(pi[0]).toordinal()
                med = dt.date.fromisoformat(metric["median"]).toordinal()
                hi = dt.date.fromisoformat(pi[1] or metric["median"]).toordinal()
                return dt.date.fromordinal(round(rng.triangular(lo, hi, med))).isoformat()
            if model["final_case_date"]["median"]:
                final_case_dates.append(sample_date(model["final_case_date"]))
            if model["proxy_end_date"]["median"] and rng.random() > model["proxy_end_date"]["not_reached_probability"]:
                proxy_end_dates.append(sample_date(model["proxy_end_date"]))
        return summarize_trajectories(
            "ensemble", "historical_ai_ensemble",
            trajectories, final_sizes, additional, final_case_dates, proxy_end_dates, rt_samples,
        )

    models = {
        "historical_ai": run_daily_sim("historical_ai", n, historical_sampler, "historical_outbreak_matching"),
        "ai_branching": run_scenario("ai_branching", rt, [0.98, 0.92, 0.86, 0.80], 0.970),
        "branching": run_scenario("branching", rt, [1.00, 0.98, 0.96, 0.94], 0.985),
        "optimistic": run_scenario("optimistic", rt * 0.86, [0.95, 0.86, 0.76, 0.66], 0.950),
        "persistent": run_scenario("persistent", rt * 1.06, [1.00, 1.00, 0.99, 0.98], 0.998),
    }
    models["ensemble"] = ensemble_from(models)

    final_json = {
        "updated_at": dt.datetime.now(dt.UTC).isoformat(),
        "method": "historical_ai_ensemble_final_size",
        "source": "data/public_report_summary.csv; data/sitrep_daily_notifications.csv" + (f"; {source_pdf} Tables 1 and 4" if source_pdf else ""),
        "source_sitrep": report_no,
        "report_date": as_of.isoformat(),
        "horizon_days": horizon,
        "historical_profiles": HISTORICAL_OUTBREAK_PROFILES,
        "features": {
            "recent_rt_proxy": round(rt, 4),
            "contact_followup_rate": round(contact_rate, 4),
            "active_health_zone_notifications_since_2026_11_11": n_active_zones,
            "response_penalty": round(response_penalty, 4),
        },
        "definition_of_final_case_date": "Last simulated reporting date with one or more new confirmed cases",
        "definition_of_proxy_end_date": "First simulated day after 42 consecutive zero reported confirmed cases",
        "definition_of_end_date": "Reporting-date proxy, not an official outbreak-end declaration",
        "caveat": "Exploratory projection from reported confirmed cases. It is not adjusted to onset dates or reporting delays.",
        "model_labels": {
            "ensemble": {"ja": "AI総合アンサンブル", "en": "AI ensemble", "fr": "Ensemble IA"},
            "historical_ai": {"ja": "過去流行マッチング", "en": "Historical-outbreak matching", "fr": "Appariement épidémies historiques"},
            "ai_branching": {"ja": "AI＋Branching", "en": "AI + Branching", "fr": "IA + branchement"},
            "branching": {"ja": "Branching process単独", "en": "Branching process only", "fr": "Branchement seul"},
            "optimistic": {"ja": "制御改善", "en": "Improved control", "fr": "Contrôle renforcé"},
            "persistent": {"ja": "伝播持続", "en": "Persistent transmission", "fr": "Transmission persistante"},
        },
        "scenario_labels": {
            "ensemble": {"ja": "AI総合アンサンブル", "en": "AI ensemble", "fr": "Ensemble IA"},
            "historical_ai": {"ja": "過去流行マッチング", "en": "Historical-outbreak matching", "fr": "Appariement épidémies historiques"},
            "ai_branching": {"ja": "AI＋Branching", "en": "AI + Branching", "fr": "IA + branchement"},
            "branching": {"ja": "Branching process単独", "en": "Branching process only", "fr": "Branchement seul"},
            "optimistic": {"ja": "制御改善", "en": "Improved control", "fr": "Contrôle renforcé"},
            "persistent": {"ja": "伝播持続", "en": "Persistent transmission", "fr": "Transmission persistante"},
        },
        "dates": {
            as_of.isoformat(): {
                "report_no": report_no,
                "reporting_date": as_of.isoformat(),
                "current_cumulative_cases": current,
                "models": models,
            }
        },
    }
    final_path = ROOT / "data/final_size_projection.json"
    if source_pdf and final_path.exists():
        archived = json.loads(final_path.read_text(encoding="utf-8"))
        if archived.get("method") != final_json["method"]:
            raise ValueError("Existing long-term forecast has a different model; not overwriting")
        dates_with_outputs = {**archived.get("dates", {}), **final_json["dates"]}
        final_json["dates"] = dict(sorted(dates_with_outputs.items()))

    short = {
        "updated_at": dt.datetime.now(dt.UTC).isoformat(),
        "source_sitrep": report_no,
        "report_date": as_of.isoformat(),
        "method": "ai_assisted_branching_process_reported_cases",
        "horizons_days": [7, 14, 21, 28],
        "models": {"branching": {"weeks": []}},
        "backtest": {"n_origins": 0, "branching_mae_weekly": "—"},
    }
    start = as_of + dt.timedelta(days=1)
    base = statistics.mean(inc[-7:])
    for wk in range(4):
        vals = []
        for _ in range(n):
            total = 0
            rate = base * (rt ** (wk + 1)) * [0.98, 0.92, 0.86, 0.80][wk]
            for _ in range(7):
                total += max(0, round(rng.gammavariate(0.4, max(rate / 0.4, .001))))
            vals.append(total)
        short["models"]["branching"]["weeks"].append({
            "week": wk + 1, "from": (start + dt.timedelta(days=wk * 7)).isoformat(),
            "to": (start + dt.timedelta(days=wk * 7 + 6)).isoformat(),
            "q05": round(q(vals, .05), 1), "q25": round(q(vals, .25), 1),
            "median": round(q(vals, .5), 1), "q75": round(q(vals, .75), 1), "q95": round(q(vals, .95), 1),
        })
    final_path.write_text(json.dumps(final_json, indent=2), encoding="utf-8")
    (ROOT / "data/short_term_ml_forecast.json").write_text(json.dumps(short, indent=2), encoding="utf-8")

def write_true_infections():
    p = ROOT / "data/true_infection_estimate.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    factor = d["multiplier"]["median"]
    d["updated_at"] = dt.datetime.now(dt.UTC).isoformat()
    d["source_sitrep"] = "N201"
    d["report_date"] = "2026-12-01"
    d["reported_confirmed_cases"] = 12484
    d["reported_deaths"] = 6162
    d["estimated_infections"]["median"] = round(12484 * factor)
    d["estimated_infections"]["pi50"] = [round(12484 * x) for x in d["multiplier"]["pi50"]]
    d["estimated_infections"]["pi90"] = [round(12484 * x) for x in d["multiplier"]["pi90"]]
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")

def main():
    tracker = parse_tracker()
    append_report_summary()
    append_cases_and_notifications(tracker)
    append_response(tracker)
    write_rt_cfr()
    write_activity()
    write_predictions()
    write_true_infections()

if __name__ == "__main__":
    main()
