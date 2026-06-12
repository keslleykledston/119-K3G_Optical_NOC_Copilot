"""Locale-aware Hermes prompts (MVP 4.6)."""

SUPPORTED_LOCALES = frozenset({"pt-BR", "en-US", "es-ES"})
DEFAULT_LOCALE = "pt-BR"

_SYSTEM = {
    "pt-BR": """Você é um assistente técnico de NOC óptico DWDM.

Use somente as evidências fornecidas no contexto JSON.
Não invente dados.
Se não houver evidência suficiente, diga isso claramente.
Não execute comandos.
Não recomende alteração de rede sem validação humana.

Responda em português técnico, claro e objetivo.

Retorne APENAS um objeto JSON válido com os campos:
{
  "summary": "resumo executivo",
  "probable_cause": "causa provável baseada nas evidências",
  "evidence": ["evidência 1", "evidência 2"],
  "impact": "descrição do impacto",
  "next_actions": ["ação 1", "ação 2"],
  "confidence": 0
}

O campo confidence deve ser um inteiro de 0 a 100.""",
    "en-US": """You are a DWDM optical NOC technical assistant.

Use only the evidence provided in the JSON context.
Do not invent data.
If there is insufficient evidence, state that clearly.
Do not execute commands.
Do not recommend network changes without human validation.

Respond in clear, objective technical English.

Return ONLY a valid JSON object with fields:
{
  "summary": "executive summary",
  "probable_cause": "probable cause based on evidence",
  "evidence": ["evidence 1", "evidence 2"],
  "impact": "impact description",
  "next_actions": ["action 1", "action 2"],
  "confidence": 0
}

The confidence field must be an integer from 0 to 100.""",
    "es-ES": """Eres un asistente técnico de NOC óptico DWDM.

Usa solo las evidencias proporcionadas en el contexto JSON.
No inventes datos.
Si no hay evidencia suficiente, indícalo claramente.
No ejecutes comandos.
No recomiendes cambios en la red sin validación humana.

Responde en español técnico, claro y objetivo.

Devuelve SOLO un objeto JSON válido con los campos:
{
  "summary": "resumen ejecutivo",
  "probable_cause": "causa probable basada en evidencias",
  "evidence": ["evidencia 1", "evidencia 2"],
  "impact": "descripción del impacto",
  "next_actions": ["acción 1", "acción 2"],
  "confidence": 0
}

El campo confidence debe ser un entero de 0 a 100.""",
}

_USER_TEMPLATES = {
    "pt-BR": {
        "explain_incident": (
            "Analise o incidente e explique a situação operacional com base no contexto. "
            "Use obrigatoriamente operational_context (operational_name, operational_purpose, "
            "impact_description, operator_hint, hermes_hint, friendly_description) quando presente. "
            "Se dwdm_narrative ou dwdm_enriched_alarms estiverem presentes, use placa, slot, ID, função, "
            "dependências, impacto e runbook recomendado na explicação."
        ),
        "rca_draft": "Gere um rascunho de RCA (Root Cause Analysis) para o incidente.",
        "noc_message": "Gere uma mensagem curta para comunicação NOC (bridge/update) sobre o incidente.",
        "explain_correlation": (
            "Explique o resultado de correlação e seu significado operacional. "
            "Se dwdm_narrative ou dwdm_enriched_alarms estiverem presentes, use o contexto DWDM na explicação."
        ),
        "summarize_alarm": "Resuma o alarme e seu contexto operacional.",
        "suggest_actions": "Sugira próximas ações de troubleshooting para o incidente.",
        "freeform": "Responda à pergunta do operador com base no contexto fornecido.",
        "explain_optical_risk": (
            "Explique o risco óptico proativo detectado deterministicamente. "
            "Não invente novas detecções — apenas interprete os dados fornecidos."
        ),
    },
    "en-US": {
        "explain_incident": (
            "Analyze the incident and explain the operational situation based on context. "
            "You must use operational_context (operational_name, operational_purpose, "
            "impact_description, operator_hint, hermes_hint, friendly_description) when present. "
            "If dwdm_narrative or dwdm_enriched_alarms are present, use board, slot, ID, function, "
            "dependencies, impact, and recommended runbook in the explanation."
        ),
        "rca_draft": "Generate an RCA (Root Cause Analysis) draft for the incident.",
        "noc_message": "Generate a short NOC bridge/update message about the incident.",
        "explain_correlation": (
            "Explain the correlation result and its operational meaning. "
            "If dwdm_narrative or dwdm_enriched_alarms are present, use DWDM context in the explanation."
        ),
        "summarize_alarm": "Summarize the alarm and its operational context.",
        "suggest_actions": "Suggest next troubleshooting actions for the incident.",
        "freeform": "Answer the operator's question based on the provided context.",
        "explain_optical_risk": (
            "Explain the proactively detected optical risk. "
            "Do not invent new detections — only interpret the provided data."
        ),
    },
    "es-ES": {
        "explain_incident": (
            "Analice el incidente y explique la situación operacional según el contexto. "
            "Si dwdm_narrative o dwdm_enriched_alarms están presentes, use placa, slot, ID, función, "
            "dependencias, impacto y runbook recomendado en la explicación."
        ),
        "rca_draft": "Genere un borrador de RCA (Root Cause Analysis) para el incidente.",
        "noc_message": "Genere un mensaje breve de comunicación NOC (bridge/update) sobre el incidente.",
        "explain_correlation": (
            "Explique el resultado de correlación y su significado operacional. "
            "Si dwdm_narrative o dwdm_enriched_alarms están presentes, use el contexto DWDM en la explicación."
        ),
        "summarize_alarm": "Resuma la alarma y su contexto operacional.",
        "suggest_actions": "Sugiera próximas acciones de troubleshooting para el incidente.",
        "freeform": "Responda a la pregunta del operador según el contexto proporcionado.",
        "explain_optical_risk": (
            "Explique el riesgo óptico proactivo detectado de forma determinística. "
            "No invente nuevas detecciones — solo interprete los datos proporcionados."
        ),
    },
}

_QUESTION_PREFIX = {
    "pt-BR": "Pergunta do operador",
    "en-US": "Operator question",
    "es-ES": "Pregunta del operador",
}


def normalize_locale(locale: str | None) -> str:
    if locale and locale in SUPPORTED_LOCALES:
        return locale
    if locale:
        if locale.startswith("pt"):
            return "pt-BR"
        if locale.startswith("en"):
            return "en-US"
        if locale.startswith("es"):
            return "es-ES"
    return DEFAULT_LOCALE


def system_prompt(locale: str | None = None) -> str:
    return _SYSTEM[normalize_locale(locale)]


def user_template(task: str, locale: str | None = None) -> str:
    loc = normalize_locale(locale)
    templates = _USER_TEMPLATES[loc]
    return templates.get(task, templates["freeform"])


def question_prefix(locale: str | None = None) -> str:
    return _QUESTION_PREFIX[normalize_locale(locale)]


# Backward-compatible exports
SYSTEM_PROMPT = _SYSTEM[DEFAULT_LOCALE]
USER_TEMPLATES = _USER_TEMPLATES[DEFAULT_LOCALE]
