from llm_client.prompts import (
    normalize_locale,
    question_prefix,
    system_prompt,
    user_template,
)


def test_normalize_locale_fallback():
    assert normalize_locale(None) == "pt-BR"
    assert normalize_locale("en-US") == "en-US"
    assert normalize_locale("fr") == "pt-BR"


def test_system_prompt_by_locale():
    pt = system_prompt("pt-BR")
    en = system_prompt("en-US")
    es = system_prompt("es-ES")

    assert "português" in pt.lower() or "portugues" in pt.lower()
    assert "english" in en.lower()
    assert "español" in es.lower() or "espanol" in es.lower()


def test_user_template_and_question_prefix():
    assert "incident" in user_template("explain_incident", "en-US").lower()
    assert question_prefix("es-ES").startswith("Pregunta")


def test_fallback_report_by_locale():
    from llm_client.fallback import build_fallback_report

    ctx = {"incident": {"title": "LOS JNDA", "status": "NEW"}}
    pt = build_fallback_report("incident_explain", ctx, [], locale="pt-BR")
    en = build_fallback_report("incident_explain", ctx, [], locale="en-US")
    es = build_fallback_report("incident_explain", ctx, [], locale="es-ES")

    assert "indisponível" in pt["summary"].lower()
    assert "unavailable" in en["summary"].lower()
    assert "no disponible" in es["summary"].lower()
