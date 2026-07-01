"""
AI email-draft helper for the B2B Leads page (LOCAL-ONLY, like the rest of B2B).

Generates a short, personalized outreach email for a lead via Gemini. The USER
reviews/edits and approves it in the app — nothing is sent from here (sending is
wired up later once the send-from mailbox is chosen).

Reuses the same Gemini keys + model fallback as the blog pipeline (blog_api.py).
"""
import json
import os
import re

import requests

# Keys come ONLY from the app's .env (loaded at startup) — never hardcoded, so
# this file is safe to commit. Set GEMINI_API_KEY_1/2 in .env (server + local).
GEMINI_API_KEYS = [k for k in (os.environ.get("GEMINI_API_KEY_1"),
                               os.environ.get("GEMINI_API_KEY_2")) if k]
GEMINI_MODELS = [
    "gemini-2.5-flash", "gemini-2.0-flash",
    "gemini-2.5-flash-lite", "gemini-2.0-flash-lite", "gemini-flash-latest",
]

# What we're pitching, per lead list — keeps the angle right.
_GOAL = {
    "industrial": "Aquashine designs and builds water & wastewater treatment systems for "
                  "industrial facilities. Offer to help with their plant's water treatment, "
                  "wastewater compliance, or water reuse.",
    "construction": "Aquashine supplies and installs water & wastewater treatment systems for "
                    "construction/EPC projects. Offer to supply treatment packages for their "
                    "projects (as a subcontractor/vendor).",
    "trading": "Aquashine manufactures water-treatment equipment (RO, MBR, desalination, "
               "packaged plants). Propose a DISTRIBUTION / partnership so they can represent "
               "and resell Aquashine systems in their market.",
    "usgov": "Aquashine supplies water & wastewater treatment systems for building projects. "
             "Offer to supply treatment packages for their US government / embassy construction "
             "projects as a specialist vendor.",
}
_DEFAULT_GOAL = _GOAL["industrial"]

_PROMPT = """You are a business-development representative for Aquashine (AKA Su Teknolojileri),
a Turkish company that designs and manufactures water-treatment and wastewater-treatment
systems: reverse osmosis, desalination, MBR/biological, packaged plants, industrial &
municipal treatment, and water reuse.

Write a SHORT, professional, personalized cold-outreach email to this contact.

Contact:
- Name: {name}
- Title: {title}
- Company: {company}
- Industry: {industry}
- Country/Region: {region}

Angle: {goal}

Rules:
- Language: {language}.
- 110-150 words, warm and professional, NOT pushy or generic.
- Personalize using their company and role. Reference their sector/region naturally.
- One clear, soft call-to-action (a brief intro call, or sharing a capability profile).
- Address them by first name. Sign off as "Aquashine Team" (no fake personal name).
- No placeholders like [Name] — use the real details above; if a detail is missing, write around it.

Return ONLY valid JSON, nothing else:
{{"subject": "<a short specific subject line>", "body": "<the email body with real line breaks>"}}"""


def _val(v):
    s = "" if v is None else str(v).strip()
    return "" if s.lower() in ("none", "nan", "nat", "—") else s


def draft_email(lead: dict, language: str = None):
    """Return (subject, body) for a personalized outreach email, or raise RuntimeError.
    `lead` is a b2b_leads row (dict-like). Language defaults to Turkish for Turkey,
    else English."""
    company = _val(lead.get("company_name")) or "your company"
    name = _val(lead.get("contact_name")) or "there"
    first_name = name.split()[0] if name != "there" else "there"
    title = _val(lead.get("contact_title")) or "—"
    industry = _val(lead.get("industry")) or "—"
    country = _val(lead.get("country"))
    region = country or "—"
    goal = _GOAL.get(str(lead.get("list") or "").strip(), _DEFAULT_GOAL)
    if not language:
        language = "Turkish" if country.lower() in ("turkey", "türkiye", "turkiye") else "English"

    prompt = _PROMPT.format(name=first_name, title=title, company=company,
                            industry=industry, region=region, goal=goal, language=language)
    body_req = {"contents": [{"parts": [{"text": prompt}]}]}

    last = None
    for key in GEMINI_API_KEYS:
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        for model in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                r = requests.post(url, headers=headers, json=body_req, timeout=60)
            except requests.RequestException as e:
                last = f"{model}: {e}"
                continue
            if r.status_code != 200:
                last = f"{model}: HTTP {r.status_code}"
                continue
            try:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                last = f"{model}: unexpected response"
                continue
            return _parse(txt)
    raise RuntimeError(f"Gemini draft failed. Last: {last}")


def _parse(txt: str):
    """Pull {subject, body} out of Gemini's reply (tolerates ```json fences)."""
    m = re.search(r"\{.*\}", txt, re.DOTALL)
    raw = m.group(0) if m else txt
    try:
        data = json.loads(raw)
        subject = str(data.get("subject", "")).strip()
        body = str(data.get("body", "")).strip()
        if subject or body:
            return subject or "Aquashine — water treatment partnership", body or txt.strip()
    except json.JSONDecodeError:
        pass
    # Fallback: no clean JSON — treat the whole thing as the body.
    return "Aquashine — water & wastewater treatment", txt.strip()
