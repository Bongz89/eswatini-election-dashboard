import pandas as pd

REQUIRED_COLS = [
    "region",
    "inkhundla",
    "stage",
    "candidate_name",
    "votes",
    "registered_voters",
]
VALID_STAGES = {"Primary", "Secondary"}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and lowercase column names."""
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    return df


def load_and_validate(results_source, ref_path="data/constituencies_ref.csv"):
    """
    Load and validate an Eswatini election results CSV.
    Returns: (clean_df, issues_df, error_message)
    """
    # 1. Load reference lookup (59 constituencies across 4 regions)
    try:
        ref_df = pd.read_csv(ref_path)
    except Exception as e:
        return None, None, f"Could not load reference file '{ref_path}': {e}"

    ref_df = normalize_columns(ref_df)
    valid_pairs = set(
        zip(ref_df["region"].astype(str).str.strip(), ref_df["inkhundla"].astype(str).str.strip())
    )

    # 2. Load uploaded CSV or file path
    try:
        df = pd.read_csv(results_source)
    except Exception as e:
        return None, None, f"Could not read CSV file: {e}"

    if df.empty:
        return None, None, "The uploaded CSV file is empty."

    # 3. Normalize headers & verify required columns
    df = normalize_columns(df)
    missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing_cols:
        return None, None, f"Missing required columns: {missing_cols}"

    # Strip whitespace in key text columns
    for col in ["region", "inkhundla", "stage", "candidate_name"]:
        df[col] = df[col].astype(str).str.strip()

    # Keep original row number for auditing (Excel-style: header is row 1)
    df["source_row"] = df.index + 2

    # 4. Coerce numeric columns (turns non-numeric text into NaN without crashing)
    df["votes_raw"] = df["votes"]
    df["votes"] = pd.to_numeric(df["votes"], errors="coerce")
    df["registered_voters"] = pd.to_numeric(df["registered_voters"], errors="coerce")

    # 5. Collect validation issues
    issues = []

    # Check A: Missing / non-numeric votes (never silently fillna(0))
    bad_votes = df["votes"].isna()
    for _, row in df[bad_votes].iterrows():
        reason = (
            "Missing/unreported votes"
            if pd.isna(row["votes_raw"]) or str(row["votes_raw"]).strip() == ""
            else f"Non-numeric votes value ('{row['votes_raw']}')"
        )
        issues.append({**row.to_dict(), "issue_reason": reason})

    # Check B: Negative votes or invalid registered_voters
    bad_neg = (df["votes"] < 0) | (df["registered_voters"] <= 0) | df["registered_voters"].isna()
    for _, row in df[bad_neg & ~bad_votes].iterrows():
        issues.append({**row.to_dict(), "issue_reason": "Negative votes or invalid registered_voters"})

    # Check C: Over-voting (votes > registered_voters)
    over_vote = df["votes"] > df["registered_voters"]
    for _, row in df[over_vote & ~bad_votes & ~bad_neg].iterrows():
        issues.append({
            **row.to_dict(),
            "issue_reason": f"Over-voting ({int(row['votes'])} > {int(row['registered_voters'])})",
        })

    # Check D: Invalid stage
    bad_stage = ~df["stage"].isin(VALID_STAGES)
    for _, row in df[bad_stage].iterrows():
        issues.append({**row.to_dict(), "issue_reason": f"Invalid stage ('{row['stage']}')"})

    # Check E: Region / Inkhundla mismatch
    mismatch = df.apply(lambda r: (r["region"], r["inkhundla"]) not in valid_pairs, axis=1)
    for _, row in df[mismatch].iterrows():
        issues.append({
            **row.to_dict(),
            "issue_reason": f"Region/Inkhundla mismatch ('{row['inkhundla']}' not in {row['region']})",
        })

    # Check F: Duplicate candidate entry
    dup_mask = df.duplicated(subset=["region", "inkhundla", "stage", "candidate_name"], keep="first")
    for _, row in df[dup_mask].iterrows():
        issues.append({**row.to_dict(), "issue_reason": "Duplicate candidate entry"})

    # 6. Build issues_df and clean_df
    issues_df = pd.DataFrame(issues)
    bad_rows = set(issues_df["source_row"]) if not issues_df.empty else set()
    clean_df = df[~df["source_row"].isin(bad_rows)].drop(columns=["votes_raw"]).reset_index(drop=True)

    return clean_df, issues_df, None
