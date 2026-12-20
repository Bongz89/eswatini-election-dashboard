import pandas as pd


def filter_by_stage(clean_df: pd.DataFrame, stage: str) -> pd.DataFrame:
    """Return rows for a single voting stage ('Primary' or 'Secondary')."""
    return clean_df[clean_df["stage"] == stage].copy()


def compute_candidate_shares(stage_df: pd.DataFrame) -> pd.DataFrame:
    """Compute each candidate's vote share (%) within their inkhundla."""
    if stage_df.empty:
        return stage_df.copy()

    df = stage_df.copy()
    totals = df.groupby("inkhundla")["votes"].transform("sum")
    df["inkhundla_total_votes"] = totals
    df["vote_share_pct"] = (df["votes"] / totals.replace(0, pd.NA) * 100).round(2)
    return df


def compute_constituency_summary(stage_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate votes, registered voters, and turnout % per inkhundla."""
    if stage_df.empty:
        return pd.DataFrame()

    summary = (
        stage_df.groupby(["region", "inkhundla"], as_index=False)
        .agg(
            total_votes=("votes", "sum"),
            registered_voters=("registered_voters", "max"),
            candidates=("candidate_name", "nunique"),
        )
    )
    summary["turnout_pct"] = (
        summary["total_votes"] / summary["registered_voters"].replace(0, pd.NA) * 100
    ).round(2)
    return summary.sort_values(["region", "inkhundla"]).reset_index(drop=True)


def compute_regional_summary(constituency_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate constituency totals up to the 4 regions."""
    if constituency_df.empty:
        return pd.DataFrame()

    reg = (
        constituency_df.groupby("region", as_index=False)
        .agg(
            constituencies_reporting=("inkhundla", "nunique"),
            total_votes=("total_votes", "sum"),
            registered_voters=("registered_voters", "sum"),
        )
    )
    reg["turnout_pct"] = (
        reg["total_votes"] / reg["registered_voters"].replace(0, pd.NA) * 100
    ).round(2)
    return reg.sort_values("total_votes", ascending=False).reset_index(drop=True)


def compute_winners(stage_df: pd.DataFrame) -> pd.DataFrame:
    """Return the leading candidate and vote margin for each inkhundla."""
    if stage_df.empty:
        return pd.DataFrame()

    rows = []
    for (region, inkhundla), group in stage_df.groupby(["region", "inkhundla"]):
        ranked = group.sort_values("votes", ascending=False).reset_index(drop=True)
        winner = ranked.iloc[0]
        runner_up_votes = ranked.iloc[1]["votes"] if len(ranked) > 1 else 0
        rows.append({
            "region": region,
            "inkhundla": inkhundla,
            "winner": winner["candidate_name"],
            "winner_votes": int(winner["votes"]),
            "runner_up_votes": int(runner_up_votes),
            "margin_votes": int(winner["votes"] - runner_up_votes),
        })
    return pd.DataFrame(rows).sort_values(["region", "inkhundla"]).reset_index(drop=True)
