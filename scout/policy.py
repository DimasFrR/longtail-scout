"""Solana Long-Tail Scout — risk policy engine (pure, no I/O, no signing).

Same shape as the PerpGlance policy the user already runs: given one
diligence snapshot, decide exactly one tier and show the working. Pure
functions so they are unit-testable without any network or key.

Tiers:
  AMAN     — score >= 70. Nothing in the numbers screams danger.
  ALERT    — score 45-69. Tradable-looking but with a real caveat; watch it.
  HINDARI  — score < 45, or a hard-rule trip (see below).

Hard rules (no score can rescue these):
  - liquidity < $5k            -> HINDARI (no exit door).
  - top-10 holders > 60%       -> HINDARI (one dump ends it).
Unknowns are penalised, never assumed safe:
  - holder data missing        -> -10 / -5 (cannot verify distribution).
  - mint/freeze authority unknown -> caps the tier at ALERT at best.
    (Day-1 note: CoinGecko token info does not expose Solana mint/freeze
    authority, so these fields are None unless a later stretch check
    fills them in. A token can never score AMAN on unknown authority.)

Scoring starts at 100 and deducts. Every deduction carries a reason
string so the report shows its working, not just a number.
"""

from . import config


def _deductions(d):
    """(total_deduction, [reasons]) for one diligence dict."""
    total = 0
    reasons = []

    def cut(points, reason):
        nonlocal total
        total += points
        reasons.append(f"-{points}: {reason}")

    liq = d.get("liquidity_usd")
    if liq is None:
        cut(15, "likuiditas tidak diketahui")
    elif liq < config.LIQ_LOW_USD:
        cut(30, f"likuiditas tipis ${liq:,.0f}")
    elif liq < config.LIQ_MED_USD:
        cut(15, f"likuiditas ${liq:,.0f}")
    elif liq < config.LIQ_OK_USD:
        cut(5, f"likuiditas ${liq:,.0f}")

    top10 = d.get("top10_pct")
    if top10 is None:
        cut(10, "distribusi top-10 holder tidak diketahui")
    elif top10 > config.TOP10_HIGH_PCT:
        cut(25, f"top-10 pegang {top10:.1f}%")
    elif top10 > config.TOP10_MED_PCT:
        cut(15, f"top-10 pegang {top10:.1f}%")
    elif top10 > config.TOP10_LOW_PCT:
        cut(5, f"top-10 pegang {top10:.1f}%")

    top1 = d.get("top1_pct")
    if top1 is not None:
        if top1 > config.TOP1_HIGH_PCT:
            cut(15, f"holder terbesar {top1:.1f}%")
        elif top1 > config.TOP1_MED_PCT:
            cut(8, f"holder terbesar {top1:.1f}%")

    holders = d.get("holder_count")
    if holders is None:
        cut(5, "jumlah holder tidak diketahui")
    elif holders < config.HOLDERS_LOW:
        cut(15, f"holder cuma {holders}")
    elif holders < config.HOLDERS_MED:
        cut(8, f"holder {holders}")

    age = d.get("pool_age_hours")
    if age is not None:
        if age < config.AGE_VERY_NEW_HOURS:
            cut(10, f"pool baru {age:.1f} jam")
        elif age < config.AGE_NEW_HOURS:
            cut(5, f"pool baru {age:.1f} jam")

    vol = d.get("volume_24h_usd")
    if vol is not None:
        if vol < config.VOL_LOW_USD:
            cut(10, f"volume 24j cuma ${vol:,.0f}")
        elif vol < config.VOL_MED_USD:
            cut(5, f"volume 24j ${vol:,.0f}")

    chg = d.get("price_change_24h_pct")
    if chg is not None:
        if chg <= config.DUMP_PCT:
            cut(10, f"turun {chg:.0f}% dalam 24j")
        elif chg >= config.PUMP_FROTH_PCT:
            cut(5, f"naik {chg:.0f}% dalam 24j (froth)")

    fdv = d.get("fdv_usd")
    if fdv is not None and liq:
        if fdv / liq > config.FDV_THIN_RATIO:
            cut(10, f"FDV ${fdv:,.0f} vs likuiditas ${liq:,.0f} (tipis)")

    mint_revoked = d.get("mint_authority_revoked")
    if mint_revoked is False:
        cut(20, "mint authority MASIH AKTIF (bisa cetak lagi)")
    elif mint_revoked is None:
        cut(10, "mint authority belum terverifikasi")
    freeze_revoked = d.get("freeze_authority_revoked")
    if freeze_revoked is False:
        cut(10, "freeze authority MASIH AKTIF")
    elif freeze_revoked is None:
        cut(5, "freeze authority belum terverifikasi")

    return total, reasons


def evaluate(diligence):
    """Score one token. Returns {tier, score, reasons, hard_rule}."""
    d = dict(diligence or {})
    liq = d.get("liquidity_usd")
    top10 = d.get("top10_pct")

    hard_rule = None
    if liq is not None and liq < config.LIQ_HINDARI_MAX_USD:
        hard_rule = f"likuiditas ${liq:,.0f} < ${config.LIQ_HINDARI_MAX_USD:,}"
    elif top10 is not None and top10 > config.TOP10_HINDARI_PCT:
        hard_rule = f"top-10 pegang {top10:.1f}% > {config.TOP10_HINDARI_PCT:.0f}%"

    total, reasons = _deductions(d)
    score = max(0, 100 - total)

    if hard_rule:
        tier = "HINDARI"
        reasons = [f"HARD RULE: {hard_rule}"] + reasons
    elif score >= config.AMAN_MIN:
        # Unknown mint/freeze authority can never be AMAN.
        if d.get("mint_authority_revoked") is None or d.get(
            "freeze_authority_revoked"
        ) is None:
            tier = "ALERT"
            reasons = ["otoritas mint/freeze belum terverifikasi — maks ALERT"] + reasons
        else:
            tier = "AMAN"
    elif score >= config.ALERT_MIN:
        tier = "ALERT"
    else:
        tier = "HINDARI"

    return {
        "tier": tier,
        "score": score,
        "reasons": reasons,
        "hard_rule": hard_rule,
    }


def tier_word(score, hard_rule=None):
    """Tier from a bare score (no authority cap applied)."""
    if hard_rule:
        return "HINDARI"
    if score >= config.AMAN_MIN:
        return "AMAN"
    if score >= config.ALERT_MIN:
        return "ALERT"
    return "HINDARI"
