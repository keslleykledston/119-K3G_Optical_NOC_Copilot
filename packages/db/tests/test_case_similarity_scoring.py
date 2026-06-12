from db.case_scoring import CaseSignature, score_signatures


def test_same_site_and_alarm_type_scores_high():
    query = CaseSignature(
        site_code="JNDA",
        alarm_types=["LOS"],
        correlation_types=["LINK_FAILURE"],
    )
    candidate = CaseSignature(
        site_code="JNDA",
        alarm_types=["LOS"],
        correlation_types=["LINK_FAILURE"],
        recommended_runbook_code="LOSS_OF_SIGNAL",
    )
    score, reasons = score_signatures(query, candidate)
    assert score > 0
    reason_names = {r["reason"] for r in reasons}
    assert "same_site" in reason_names
    assert "same_alarm_type" in reason_names
    assert "same_correlation_type" in reason_names
    assert score <= 100


def test_adjacent_site_scores_lower_than_same_site():
    query = CaseSignature(site_code="JNDA", adjacent_sites=["MNS"])
    same = CaseSignature(site_code="JNDA")
    adjacent = CaseSignature(site_code="MNS", adjacent_sites=["JNDA"])

    same_score, _ = score_signatures(query, same)
    adj_score, reasons = score_signatures(query, adjacent)
    assert same_score > adj_score
    assert any(r["reason"] == "adjacent_site" for r in reasons)


def test_no_overlap_returns_zero():
    query = CaseSignature(site_code="AAA", alarm_types=["LOS"])
    candidate = CaseSignature(site_code="ZZZ", alarm_types=["POUT"])
    score, reasons = score_signatures(query, candidate)
    assert score == 0
    assert reasons == []
