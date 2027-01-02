"""Decide delivery from a scoped assertion, independently recorded risks and live evidence."""

EDITS = {"Fix", "Simplify", "Revert"}
OUTCOMES = {"Accept": "Accepted", "Disprove": "Disproved", "Defer": "Deferred"}
ACTIONS = EDITS | OUTCOMES.keys()
OPEN = {"Partial", "Open", "Unverified"}
SETTLED = {"Fixed", "Accepted", "Disproved"}
REGRESSIONS = {"Clear", "Nonblocking", "Blocking", "Unverified"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(obj, key):
    value = obj.get(key) if isinstance(obj, dict) else None
    require(isinstance(value, str) and value.strip().lower() not in ("", "todo", "tbd", "..."),
            f"Supply a concrete {key}.")
    return value.strip()


def token(item, key, allowed):
    """Machine tokens must mean the same thing before and after writing the input as JSON."""
    value = item.get(key) if isinstance(item, dict) else None
    require(isinstance(value, str) and value in allowed, f"{key}: expected one of {sorted(allowed)}.")
    return value


def assessment(obj, name, allowed):
    item = obj.get(name)
    status = token(item, "status", allowed)
    text(item, "evidence")
    return status


def decisions(plan, selected):
    """A selected claim belongs to one cause and one remedy. Outcomes remain per claim."""
    groups = plan.get("groups")
    require(isinstance(groups, list), "Expected a groups array.")
    actions = {}
    for group in groups:
        for field in ("cause", "reason", "expect"):
            text(group, field)
        action = token(group, "action", ACTIONS)
        ids = group.get("ids")
        require(isinstance(ids, list) and ids, "List the source IDs for each group.")
        for key in ids:
            require(isinstance(key, str) and key in selected, f"Unknown or unselected finding {key}.")
            require(key not in actions, f"Duplicate decision for {key}.")
            actions[key] = action
    require(set(actions) == selected, f"Missing decisions for {sorted(selected - actions.keys())}.")
    return actions


def remaining_risks(prior, result):
    """Silence or a clean B→C assessment never settles an earlier independent regression."""
    reviews = result.get("risk_resolutions", {})
    require(isinstance(reviews, dict) and reviews.keys() <= prior.keys(),
            "Resolve only risks from the current comparison. Recheck the prior records.")
    remaining = dict(prior)
    for ref in reviews:
        status = assessment(reviews, ref, {"Resolved", "Accepted", "Open"})
        if status == "Resolved":
            del remaining[ref]
            continue
        risk = prior[ref].copy()
        if "acceptance" in risk:
            risk["status"] = risk.pop("original_status")
            del risk["acceptance"]
        if status == "Accepted":
            text(reviews[ref], "authority")
            risk.update(original_status=risk["status"], status=status, acceptance=reviews[ref])
        remaining[ref] = risk
    return remaining


def verdict(context, result, *, has_delta=True):
    """Separate the goal, selected issues, this delta and outstanding delivery risks."""
    goal = assessment(result, "requirement", {"Met", "Unmet", "Unverified"})
    regressions = assessment(result, "regressions", REGRESSIONS)
    for field in ("cumulative", "checks", "direct_coverage"):
        text(result, field)
    outcomes = result.get("findings")
    actions = context["actions"]
    require(isinstance(outcomes, dict) and outcomes.keys() == actions.keys(),
            "Verify each selected ID exactly once. Keep independent new issues in regressions.")
    unresolved, deferred, accepted = [], [], []
    for key, action in actions.items():
        expected = OUTCOMES.get(action, "Fixed")
        status = assessment(outcomes, key, OPEN | {expected})
        if status == "Fixed":
            require(has_delta, "No repair delta. Verify the original B or account for already-resolved claims.")
        elif status in OPEN:
            unresolved.append(key)
        elif status == "Deferred":
            deferred.append(key)
        elif status == "Accepted":
            accepted.append(key)

    source = context["source"]
    findings = source["findings"]
    skipped = sorted(findings.keys() - actions.keys())
    prior = context.get("prior_settlements", {})
    retained = result.get("retained", {})
    require(isinstance(retained, dict) and retained.keys() <= prior.keys(),
            "Retain only previously settled IDs outside this round's selection.")
    for key in retained:
        if assessment(retained, key, {prior[key]["status"]}) == "Accepted":
            accepted.append(key)
    remaining = [key for key in skipped if key not in retained] + deferred + unresolved
    severities = {findings[key] for key in remaining}
    risks = remaining_risks(context.get("prior_regressions", {}), result)
    risk_statuses = {risk["status"] for risk in risks.values()} | {regressions}
    gaps = "Closed"
    if source["incomplete"] or "gaps" in result:
        gaps = assessment(result, "gaps", {"Closed", "Open"})

    if severities & {"high", "Blocker"} or "Blocking" in risk_statuses:
        delivery = "Blocked"
    elif unresolved or goal == "Unmet" or (deferred and context["selection"] != "priority"):
        delivery = "Incomplete"
    elif (gaps == "Open" or goal == "Unverified" or "Unverified" in risk_statuses
          or severities & {"medium", "Major", "Question"}):
        delivery = "Needs review"
    elif remaining or accepted or risks or regressions == "Nonblocking":
        delivery = "Ready with caveats"
    else:
        delivery = "Ready"
    return {
        "requirement": goal, "unresolved": unresolved, "deferred": deferred,
        "accepted": accepted, "not_selected": skipped, "retained": sorted(retained),
        "regressions": regressions, "prior_regressions": {ref: risk["status"] for ref, risk in risks.items()},
        "coverage_gaps": gaps, "delivery": delivery,
    }
