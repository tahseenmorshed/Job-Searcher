"""Turn an assessment's per-criterion ratings into a score and a rating.

This runs whenever results are shown (assess.py --show, the API), not when they're saved,
so changing a weight or threshold here re-rates every saved assessment with no new AI calls.
"""

import json
import tomllib
from pathlib import Path

import checks

# How much the employer cares about a criterion it explicitly asks for (requirements, desirable,
# nice to have). Jev decides which level. Only these can cap the rating.
IMPORTANCE_WEIGHT = {"must_have": 3, "preferred": 2, "bonus": 1}
# Boilerplate like "strong communicator" counts for a quarter, so it can't inflate the score.
GENERIC_FACTOR = 0.25

# What the listing only describes in the work, rather than asks for, counts a little, at a fixed
# weight (Jev's importance isn't used: it rated 99% of duties must-have, as the role does
# involve them):
# - a skill named only in the duties ("work within the IEC 62304 framework"), reqs-v3 on
FROM_DUTIES_WEIGHT = 1
# - a duty ("you'll work with the research team"), reqs-v2 on
DUTY_WEIGHT = 0.5
# Together they get at most this share of a job's total weight, scaled down to fit, so most of
# the score is always what the listing asks for. At 0.5 per duty, 90% of jobs were already under
# 14%; the limit reins in listings with a long duty list and a short requirements list.
DESCRIBED_MAX_SHARE = 0.15

# How well the resume covers a criterion: its "fit" (0-1), then lowered when it's only a similar
# skill or wasn't done at work.
# Jev's levels, lowest first, as numbered in its answers ("0" is none). The depth a listing needs
# uses the same scale without none, so its "0" is basic.
LEVEL_ORDER = ["none", "basic", "working", "strong", "expert"]
# assess-v8-jev on: fit is the candidate's level against the depth the listing needs. Meeting or
# beating it is full marks; each level short loses more. Having none of it is 0 whatever's needed.
SHORT_BY_SCORE = {0: 1.0, 1: 0.65, 2: 0.3, 3: 0.1}
# assess-v6-jev and v7: no depth was asked and levels were relative to the candidate, so fit is the level alone.
LEVEL_SCORE = {"expert": 1.0, "strong": 0.85, "working": 0.6, "basic": 0.3, "none": 0.0}
EQUIVALENT_FACTOR = 0.75   # a close equivalent (C# for Java); 1 when the listing accepts equivalents
NOT_AT_WORK_FACTOR = 0.8   # only in study or side projects
# A must-have holds the rating down when its fit (before the factors above) is below a limit:
# about two levels short or missing, or about one level short of what's needed. Fit is weighted by
# Jev's probabilities, so a split answer (Git: 41% basic, 34% strong) only caps when it leans low.
LEVEL_CAP_BELOW = [(0.15, "stretch"), (0.45, "match")]
# A credential (assess-v7-jev on) scores the probability it's held; a must-have one that's
# probably not held holds the rating down.
CREDENTIAL_CAP = "stretch"
# Older versions' match labels (before assess-v6-jev), so their saved results still score.
MATCH_SCORE = {"direct": 1.0, "transferable": 0.75, "side_project": 0.5, "stretch": 0.25, "none": 0.0}
MATCH_CAPS = {"none": "stretch", "stretch": "match"}

# Years asked for a requirement ("5+ years of Java") are scored as their own row, worth this share
# of the requirement's weight: years have / years asked, at most 1. Being short only caps the
# rating when it's by more than max_years_gap (preferences.toml, the same tolerance triage uses).
YEARS_SHARE = 0.5

# Minimum score (0-100) for each rating, best first. Anything lower is not_suitable.
# First guesses: tune these after comparing with your own ratings.
THRESHOLDS = [(85, "very_strong"), (70, "strong"), (55, "match"), (35, "stretch")]
RATINGS = ["very_strong", "strong", "match", "stretch", "not_suitable"]  # best first
LABELS = {"very_strong": "Very strong match", "strong": "Strong match", "match": "Match",
          "stretch": "Stretch", "not_suitable": "Not suitable"}

_prefs = tomllib.loads(Path("preferences.toml").read_text())
_candidate = _prefs.get("candidate", {})
MAX_YEARS_GAP = _prefs.get("max_years_gap", 3)
HAS_CLEARANCE = _candidate.get("security_clearance", "none").lower() != "none"


def fit(jev):
    """0-1: the candidate's level against the depth needed, averaged over Jev's probabilities for
    both, so an answer split between levels lands between them instead of on whichever was
    slightly ahead. Before assess-v8-jev (no depth asked), the level's own score."""
    have = {int(level): p for level, p in jev["match_probabilities"].items()}
    if "depth_probabilities" not in jev:
        return sum(p * LEVEL_SCORE[LEVEL_ORDER[level]] for level, p in have.items())
    need = {int(level) + 1: p for level, p in jev["depth_probabilities"].items()}  # depth "0" is basic
    return sum(ph * pn * (0.0 if h == 0 else SHORT_BY_SCORE[max(0, n - h)])
               for h, ph in have.items() for n, pn in need.items())


def criterion_score(c):
    """0-1 for one criterion. When the listing accepts equivalents ("or similar"), a close
    equivalent counts as fully meeting it. Sets "exact", "at_work" and "fit" (None for older
    versions and credentials)."""
    c["exact"] = c["at_work"] = c["fit"] = None
    jev = c.get("jev") or {}
    if "held_probability" in jev:  # a credential, assess-v7-jev on
        return jev["held_probability"]
    if "exact_probability" not in jev:  # before assess-v6-jev
        if c["flexible"] and c["match"] == "transferable":
            return 1.0
        return MATCH_SCORE[c["match"]]
    c["exact"] = jev["exact_probability"] >= 0.5
    c["at_work"] = jev["at_work_probability"] >= 0.5
    score = c["fit"] = fit(jev)
    if not c["exact"] and not c["flexible"]:
        score *= EQUIVALENT_FACTOR
    if not c["at_work"]:
        score *= NOT_AT_WORK_FACTOR
    return score


def years_rows(criteria):
    """A row for each requirement with years asked (assess-v6-jev on), scored on its own."""
    rows = []
    for i, c in enumerate(criteria):
        jev = c.get("jev") or {}
        if not jev.get("years_asked"):
            continue
        asked, have = jev["years_asked"], jev["years_have"]
        rows.append({"position": i, "requirement": f"{asked}+ years: {c['requirement']}",
                     "years_asked": asked, "years_have": have, "score": min(1.0, have / asked),
                     "importance": c["importance"], "generic": c["generic"]})
    return rows


def is_duty(c):
    return (c.get("jev") or {}).get("kind") == "duty"


def from_duties(c):
    """A skill (not a duty) the listing names only in its description of the work."""
    return bool((c.get("jev") or {}).get("from_duties")) and not is_duty(c)


def apply_weights(criteria, years=()):
    """Set each criterion's "weight", "base_weight" (before the DESCRIBED_MAX_SHARE limit) and
    "described" (True for what the listing only describes in the work: duties, and skills named
    only there). Changes the criteria in place. Returns the factor the described weights were
    scaled by (1 if the limit wasn't reached)."""
    # A listing with nothing asked for outside the duties has only the duties to go on, so its
    # skills count as asked for. (reqs-v3 tells Haiku to mark none of them then, but just in case.)
    any_asked = any(not is_duty(c) and not from_duties(c) for c in criteria)
    for c in criteria:
        c["described"] = is_duty(c) or (from_duties(c) and any_asked)
        if is_duty(c):
            base = DUTY_WEIGHT
        elif c["described"]:
            base = FROM_DUTIES_WEIGHT
        else:
            base = IMPORTANCE_WEIGHT[c["importance"]]
        c["weight"] = c["base_weight"] = base * (GENERIC_FACTOR if c["generic"] else 1)
    for y in years:  # a years row is worth a share of its requirement, and is described if it is
        parent = criteria[y["position"]]
        y["described"] = parent["described"]
        y["weight"] = y["base_weight"] = YEARS_SHARE * parent["base_weight"]
    rows = [*criteria, *years]

    asked = sum(c["weight"] for c in rows if not c["described"])
    described = sum(c["weight"] for c in rows if c["described"])
    allowed = DESCRIBED_MAX_SHARE / (1 - DESCRIBED_MAX_SHARE) * asked
    if described <= allowed:
        return 1.0
    for c in rows:
        if c["described"]:
            c["weight"] *= allowed / described
    return allowed / described


def criterion_cap(c):
    """The rating a must-have criterion holds the job to, or None."""
    jev = c.get("jev") or {}
    if "held_probability" in jev:
        return CREDENTIAL_CAP if jev["held_probability"] < 0.5 else None
    if c["fit"] is not None:
        return next((cap for below, cap in LEVEL_CAP_BELOW if c["fit"] < below), None)
    return MATCH_CAPS.get(c["match"])


def lower(rating, cap):
    """The worse of two ratings."""
    return max(rating, cap, key=RATINGS.index)


def rate(criteria, clearance_requirement):
    """Return {"score", "rating", "caps", "breakdown"}. caps lists the rules that held the rating
    down; breakdown has the totals behind the score, for the scoring matrix in the web UI. Sets
    each criterion's "weight", "base_weight", "described", "score", "points" and "cap" (the
    rating it holds the job to, or None)."""
    years = years_rows(criteria)
    scaled_by = apply_weights(criteria, years)
    for c in criteria:
        c["score"] = criterion_score(c)
    rows = [*criteria, *years]
    for c in rows:
        c["points"] = c["weight"] * c["score"]
        c["cap"] = None
    total = sum(c["weight"] for c in rows)
    earned = sum(c["points"] for c in rows)
    score = round(100 * earned / total) if total else 0
    rating = next((name for minimum, name in THRESHOLDS if score >= minimum), "not_suitable")
    score_rating = rating

    caps = []
    for c in criteria:
        if c["importance"] != "must_have" or c["generic"] or c["described"]:
            continue
        c["cap"] = criterion_cap(c)
        if c["cap"]:
            missing = c["cap"] == "stretch"
            caps.append(f"{'Missing must-have' if missing else 'Big gap on must-have'}: {c['requirement']}")
            rating = lower(rating, c["cap"])
    for y in years:
        short = y["years_asked"] - y["years_have"]
        if y["importance"] == "must_have" and not y["generic"] and not y["described"] and short > MAX_YEARS_GAP:
            y["cap"] = "stretch"
            caps.append(f"{y['years_have']:g} of {y['years_asked']} years: {criteria[y['position']]['requirement']}")
            rating = lower(rating, y["cap"])
    if clearance_requirement == "must_already_hold" and not HAS_CLEARANCE:
        rating = "not_suitable"
        caps.append("Needs an existing security clearance")
    described = sum(c["weight"] for c in rows if c["described"])
    breakdown = {
        "earned": earned, "possible": total,
        "score_rating": score_rating,  # the rating from the score alone, before any cap
        "described_share": described / total if total else 0,
        "described_max_share": DESCRIBED_MAX_SHARE, "described_scaled_by": scaled_by,
        "thresholds": THRESHOLDS,
        "match_scores": {**LEVEL_SCORE} if any(c["exact"] is not None for c in criteria) else MATCH_SCORE,
        "level_cap_below": LEVEL_CAP_BELOW,
        "short_by_scores": SHORT_BY_SCORE if any("depth_probabilities" in (c.get("jev") or {}) for c in criteria) else None,
        "equivalent_factor": EQUIVALENT_FACTOR, "not_at_work_factor": NOT_AT_WORK_FACTOR,
        "years_share": YEARS_SHARE, "max_years_gap": MAX_YEARS_GAP,
    }
    return {"score": score, "rating": rating, "caps": caps, "years_checks": years, "breakdown": breakdown}


def latest_version(conn):
    row = conn.execute("SELECT assess_version FROM assessments ORDER BY assessed_at DESC LIMIT 1").fetchone()
    return row[0] if row else None


def rated_assessments(conn, version):
    """{job_id: assessment} for one assess version, each with its criteria, score, rating and caps."""
    resumes = {}  # prompt_hash -> resume text the model saw
    found = {}
    rows = conn.execute(
        """SELECT a.*, j.title, j.company, j.location, j.work_arrangement, j.employment_type, j.description
           FROM assessments a JOIN jobs j ON j.id = a.job_id WHERE a.assess_version = ?""",
        (version,),
    )
    for row in rows:
        a = dict(row)
        for key in ("strengths", "gaps", "lead_with"):
            a[key] = json.loads(a[key] or "[]")
        a["criteria"] = [
            {**dict(c), "generic": bool(c["generic"]), "flexible": bool(c["flexible"]),
             "resume_quotes": json.loads(c["resume_quotes"] or "[]"),
             "jev": json.loads(c["jev"]) if c["jev"] else None}
            for c in conn.execute(
                "SELECT * FROM assessment_criteria WHERE assessment_id = ? ORDER BY position", (a["id"],))
        ]
        a.update(rate(a["criteria"], a["clearance_requirement"]))  # also sets each criterion's weight and score

        if a["prompt_hash"] not in resumes:
            saved = conn.execute("SELECT system_text FROM prompt_versions WHERE prompt_hash = ?",
                                 (a["prompt_hash"],)).fetchone()
            resumes[a["prompt_hash"]] = checks.resume_from_system(saved[0] if saved else "")
        # The listing as the model saw it (same fields as assess.listing_message).
        listing = "\n".join(a.pop(k) or "" for k in
                            ("title", "company", "location", "work_arrangement", "employment_type", "description"))
        checks.check_assessment(a, listing, resumes[a["prompt_hash"]])
        found[a["job_id"]] = a
    return found
