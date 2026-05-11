from __future__ import annotations

import pandas as pd


def _str(val) -> str | None:
    return str(val).strip() if val is not None else None


def _first(lst) -> str | None:
    if isinstance(lst, list) and lst:
        return _str(lst[0])
    return None


def _flag(record: dict, key: str) -> bool:
    return record.get(key) == "1"


def transform_adverse_events(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        ps = r.get("primarysource") or {}
        rows.append({
            "SAFETYREPORTID": _str(r.get("safetyreportid")),
            "RECEIVEDATE": _str(r.get("receivedate")),
            "RECEIPTDATE": _str(r.get("receiptdate")),
            "TRANSMISSIONDATE": _str(r.get("transmissiondate")),
            "SERIOUS": r.get("serious") == "1",
            "SERIOUSNESS_DEATH": _flag(r, "seriousnessdeath"),
            "SERIOUSNESS_DISABLING": _flag(r, "seriousnessdisabling"),
            "SERIOUSNESS_HOSPITALIZATION": _flag(r, "seriousnesshospitalization"),
            "SERIOUSNESS_LIFETHREATENING": _flag(r, "seriousnesslifethreatening"),
            "SERIOUSNESS_OTHER": _flag(r, "seriousnessother"),
            "REPORT_TYPE": _str(r.get("reporttype")),
            "OCCUR_COUNTRY": _str(r.get("occurcountry")),
            "PRIMARY_SOURCE_COUNTRY": _str(r.get("primarysourcecountry")),
            "REPORTER_QUALIFICATION": _str(ps.get("qualification")),
            "REPORTER_COUNTRY": _str(ps.get("reportercountry")),
            "COMPANY_NUMB": _str(r.get("companynumb")),
        })
    df = pd.DataFrame(rows)
    for col in ("RECEIVEDATE", "RECEIPTDATE", "TRANSMISSIONDATE"):
        df[col] = pd.to_datetime(df[col], format="%Y%m%d", errors="coerce").dt.date
    return df


def transform_reactions(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        report_id = _str(r.get("safetyreportid"))
        patient = r.get("patient") or {}
        for reaction in patient.get("reaction") or []:
            rows.append({
                "SAFETYREPORTID": report_id,
                "REACTION_MEDDRA_PT": _str(reaction.get("reactionmeddrapt")),
                "REACTION_MEDDRA_VERSION": _str(reaction.get("reactionmeddraversionpt")),
                "REACTION_OUTCOME": _str(reaction.get("reactionoutcome")),
            })
    df = pd.DataFrame(rows) if rows else pd.DataFrame(
        columns=["SAFETYREPORTID", "REACTION_MEDDRA_PT", "REACTION_MEDDRA_VERSION", "REACTION_OUTCOME"]
    )
    return df.drop_duplicates(subset=["SAFETYREPORTID", "REACTION_MEDDRA_PT"])


def transform_drugs(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        report_id = _str(r.get("safetyreportid"))
        patient = r.get("patient") or {}
        for seq, drug in enumerate(patient.get("drug") or []):
            openfda = drug.get("openfda") or {}
            rows.append({
                "SAFETYREPORTID": report_id,
                "DRUG_SEQ": seq,
                "MEDICINAL_PRODUCT": _str(drug.get("medicinalproduct")),
                "DRUG_CHARACTERIZATION": _str(drug.get("drugcharacterization")),
                "DRUG_ADMINISTRATION_ROUTE": _str(drug.get("drugadministrationroute")),
                "DRUG_INDICATION": _str(drug.get("drugindication")),
                "DRUG_DOSAGE_TEXT": _str(drug.get("drugdosagetext")),
                "ACTION_DRUG": _str(drug.get("actiondrug")),
                "BRAND_NAME": _first(openfda.get("brand_name")),
                "GENERIC_NAME": _first(openfda.get("generic_name")),
                "MANUFACTURER_NAME": _first(openfda.get("manufacturer_name")),
                "PHARM_CLASS_EPC": _first(openfda.get("pharm_class_epc")),
                "PRODUCT_NDC": _first(openfda.get("product_ndc")),
                "RXCUI": _first(openfda.get("rxcui")),
            })
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=[
        "SAFETYREPORTID", "DRUG_SEQ", "MEDICINAL_PRODUCT", "DRUG_CHARACTERIZATION",
        "DRUG_ADMINISTRATION_ROUTE", "DRUG_INDICATION", "DRUG_DOSAGE_TEXT",
        "ACTION_DRUG", "BRAND_NAME", "GENERIC_NAME", "MANUFACTURER_NAME",
        "PHARM_CLASS_EPC", "PRODUCT_NDC", "RXCUI",
    ])
