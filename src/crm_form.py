import streamlit as st
from datetime import datetime
from src.database import insert_deal, get_latest_company_info, deal_exists
from src.loader import get_exchange_rates, convert_to_eur, CURRENCY_NORMALIZE


# Each salesperson's quotation prefix is pre-filled in the new-deal form so they
# only type the sequence digits. Format: T-{INITIALS}{YY} (e.g. T-CK26).
# Explicit map (not auto-initials) so Gökşen Özgümüş -> GO, not GÖ.
QUOTATION_INITIALS = {
    "Furkan Sönmez": "FS",
    "Cüneyt Kaya": "CK",
    "Nursena Ekinci": "NE",
    "Gülay Kaya": "GK",
    "Gökşen Özgümüş": "GO",
}

_TR_FOLD = {"Ö": "O", "Ü": "U", "Ş": "S", "İ": "I", "Ğ": "G", "Ç": "C"}


def quotation_prefix(full_name: str) -> str:
    """Return the quotation-number prefix for a salesperson, e.g. 'T-CK26'."""
    yy = datetime.now().strftime("%y")
    ini = QUOTATION_INITIALS.get(full_name)
    if not ini:  # fallback for any unmapped name: first letters, Turkish-folded
        ini = "".join(_TR_FOLD.get(p[0].upper(), p[0].upper())
                      for p in (full_name or "").split() if p)
    return f"T-{ini}{yy}"


def _prefill_idx(options, value):
    """Index of value in options, or None (empty selectbox) if not present.
    Lets a field start blank, but pre-fill when a returning customer is chosen."""
    if value is not None and value in options:
        return options.index(value)
    return None

SALESPEOPLE = ["Furkan Sönmez", "Cüneyt Kaya", "Nursena Ekinci", "Gülay Kaya"]

STATUS_OPTIONS = [
    "Teklif aşamasında",
    "Müşteri değerlendirmesinde",
    "Satış kazanıldı",
    "Satış kaybedildi",
    "İş iptal edildi",
    "Proje aşamasında",
]

JOB_STATUS_OPTIONS = [
    "Sıcak",
    "Çok sıcak",
    "İhale",
    "Proje aşamasında",
]

CURRENCY_OPTIONS = ["EURO", "USD", "TRY"]
SOURCE_OPTIONS = ["Mail", "Telefon", "Whatsapp", "Referans", "Diğer"]

CATEGORY_OPTIONS = [
    "Su Arıtma Ticari",
    "Su Arıtma Endüstriyel",
    "Su Arıtma Ekipmanlar",
    "Atık Su Arıtma Paketler",
    "Atık Su Arıtma Endüstriyel",
    "Atık Su Arıtma Ekipmanlar",
    "Atık Su Geri Kazanım",
    "Gri Su / Yağmur Suyu Arıtma",
    "Paket Tip Terfi Üniteleri",
    "Kimyasal Dozaj Skidleri",
    "Elektrik Otomasyon Sistemleri",
    "Konteyner Tip Arıtma Sistemleri",
    "SWAS",
    "Evsel İçme Suyu Ters Ozmoz Sistemleri",
    "Sarf Malzeme ve Yedekler",
    "Periyodik Bakım",
    "Servis",
    "Diğer",
]

SECTOR_OPTIONS = [
    "İLBANK",
    "DSİ",
    "Adalet Bakanlığı",
    "TOKİ",
    "Enerji Santralleri",
    "US Projeleri",
    "Genel Endüstri (Demir Çelik, Gıda, Liman VB)",
    "Ulaştırma Bakanlığı",
    "Sağlık Bakanlığı",
    "MEB",
    "Genel",
]

REGION_OPTIONS = ["Yurt İçi", "Yurt Dışı"]

# Used only when region == "Yurt Dışı". Türkiye omitted (that's Yurt İçi).
COUNTRY_OPTIONS = [
    "—",
    "Afganistan", "Almanya", "Amerika Birleşik Devletleri", "Andorra", "Angola",
    "Antigua ve Barbuda", "Arjantin", "Arnavutluk", "Avustralya", "Avusturya",
    "Azerbaycan", "Bahamalar", "Bahreyn", "Bangladeş", "Barbados", "Belçika",
    "Belize", "Benin", "Beyaz Rusya", "Bhutan", "Birleşik Arap Emirlikleri",
    "Birleşik Krallık", "Bolivya", "Bosna-Hersek", "Botsvana", "Brezilya",
    "Brunei", "Bulgaristan", "Burkina Faso", "Burundi", "Cape Verde", "Cezayir",
    "Cibuti", "Çad", "Çek Cumhuriyeti", "Çin", "Danimarka", "Doğu Timor",
    "Dominik Cumhuriyeti", "Dominika", "Ekvador", "Ekvator Ginesi", "El Salvador",
    "Endonezya", "Eritre", "Ermenistan", "Estonya", "Esvatini", "Etiyopya",
    "Fas", "Fiji", "Fildişi Sahili", "Filipinler", "Filistin", "Finlandiya",
    "Fransa", "Gabon", "Gambiya", "Gana", "Gine", "Gine-Bissau", "Granada",
    "Guatemala", "Guyana", "Güney Afrika", "Güney Kore", "Güney Sudan",
    "Gürcistan", "Haiti", "Hindistan", "Hırvatistan", "Hollanda", "Honduras",
    "Irak", "İran", "İrlanda", "İspanya", "İsrail", "İsveç", "İsviçre", "İtalya",
    "İzlanda", "Jamaika", "Japonya", "Kamboçya", "Kamerun", "Kanada", "Karadağ",
    "Katar", "Kazakistan", "Kenya", "Kıbrıs", "Kırgızistan", "Kiribati",
    "Kolombiya", "Komorlar", "Kongo Cumhuriyeti", "Kongo Demokratik Cumhuriyeti",
    "Kosova", "Kosta Rika", "Kuveyt", "Kuzey Kore", "Kuzey Makedonya", "Küba",
    "Laos", "Lesotho", "Letonya", "Liberya", "Libya", "Liechtenstein", "Litvanya",
    "Lübnan", "Lüksemburg", "Macaristan", "Madagaskar", "Malavi", "Maldivler",
    "Malezya", "Mali", "Malta", "Marshall Adaları", "Meksika", "Mısır",
    "Mikronezya", "Moğolistan", "Moldova", "Monako", "Moritanya", "Mozambik",
    "Myanmar", "Namibya", "Nauru", "Nepal", "Nijer", "Nijerya", "Nikaragua",
    "Norveç", "Orta Afrika Cumhuriyeti", "Özbekistan", "Pakistan", "Palau",
    "Panama", "Papua Yeni Gine", "Paraguay", "Peru", "Polonya", "Portekiz",
    "Romanya", "Ruanda", "Rusya", "Saint Kitts ve Nevis", "Saint Lucia",
    "Saint Vincent ve Grenadinler", "Samoa", "San Marino", "Sao Tome ve Principe",
    "Senegal", "Seyşeller", "Sırbistan", "Sierra Leone", "Singapur", "Slovakya",
    "Slovenya", "Solomon Adaları", "Somali", "Sri Lanka", "Sudan", "Surinam",
    "Suriye", "Suudi Arabistan", "Şili", "Tacikistan", "Tanzanya", "Tayland",
    "Tayvan", "Togo", "Tonga", "Trinidad ve Tobago", "Tunus", "Tuvalu",
    "Türkmenistan", "Uganda", "Ukrayna", "Umman", "Uruguay", "Ürdün", "Vanuatu",
    "Vatikan", "Venezuela", "Vietnam", "Yemen", "Yeni Zelanda", "Yunanistan",
    "Zambiya", "Zimbabve",
]

TRANSLATIONS = {
    "EN": {
        "title": "➕ New Deal Entry",
        "returning_customer": "🔁 Returning customer? (auto-fills company info — optional)",
        "new_company": "— New / not listed —",
        "choose": "Choose...",
        "req_note": "Fields marked * are required.",
        "phone_email_hint": "ℹ️ At least a phone number or an email is required.",
        "error_missing": "❌ Please fill in the required fields:",
        "error_phone_email": "❌ Please provide at least a phone number or an email.",
        "salesperson": "👤 Salesperson",
        "request_date": "📅 Request Date",
        "quote_date": "📅 Quote Date",
        "quote_date_hint": "ℹ️ Only when a proposal was sent (Teklif verildi). Leave empty if not sent.",
        "contract_date": "📝 Contract Date",
        "contract_date_hint": "ℹ️ Date the contract was signed. Once the deal is won, revenue is reported in this date's period (falls back to the quote date until filled).",
        "error_quote_date_conflict": "❌ Quote Status is “Teklif verilmedi” (proposal not sent) — you can’t set a Quote Date. Clear the Quote Date or change the Quote Status.",
        "error_quote_date_required": "❌ Quote Status is “Teklif verildi” (proposal sent) — a Quote Date is required.",
        "quotation_number": "🔢 Quotation Number",
        "category": "🏷️ Category",
        "category_other": "✏️ Other category (type here if you chose 'Diğer')",
        "error_category_other": "❌ You selected 'Diğer' — please type the category.",
        "client_firm": "🏢 Client Firm",
        "sector": "🏭 Sector",
        "region": "🌍 Region",
        "country": "🗺️ Country (only if International)",
        "requester": "👤 Requester Name",
        "phone": "📞 Phone",
        "email": "📧 Email",
        "source": "📡 Source",
        "request_summary": "📝 Offer Name",
        "job_status": "🔥 Job Status",
        "expected_close_date": "📅 Expected Close Date",
        "quote_status": "📋 Quote Status",
        "result_status": "✅ Result Status",
        "cost_value": "🧾 Cost Value",
        "sale_value": "💶 Sale Value",
        "currency": "💱 Currency",
        "file_location": "📁 File Location",
        "notes": "📌 Notes",
        "deadline_date": "⏰ Response Deadline (optional)",
        "save": "💾 Save Deal",
        "success": "✅ Deal saved successfully for",
        "error_required": "❌ Quotation Number, Client Firm and Requester are required!",
        "error_duplicate": "❌ A deal with quotation number '{q}' already exists. It was not saved again. To change it, open it from the Deals list. For a new deal, use a different quotation number.",
        "error_save": "❌ Error saving deal:",
        "adding_for": "Adding deal for:",
    },
    "TR": {
        "title": "➕ Yeni Satış Girişi",
        "returning_customer": "🔁 Daha önce çalıştığımız firma? (firma bilgilerini otomatik doldurur — isteğe bağlı)",
        "new_company": "— Yeni / listede yok —",
        "choose": "Seçiniz...",
        "req_note": "* ile işaretli alanlar zorunludur.",
        "phone_email_hint": "ℹ️ En az telefon veya e-posta gereklidir.",
        "error_missing": "❌ Lütfen zorunlu alanları doldurun:",
        "error_phone_email": "❌ Lütfen en az telefon veya e-posta girin.",
        "salesperson": "👤 Satış Temsilcisi",
        "request_date": "📅 Talep Tarihi",
        "quote_date": "📅 Teklif Tarihi",
        "quote_date_hint": "ℹ️ Sadece teklif verildiyse girilir. Teklif verilmediyse boş bırakın.",
        "contract_date": "📝 Sözleşme Tarihi",
        "contract_date_hint": "ℹ️ Sözleşmenin imzalandığı tarih. Satış kazanıldığında gelir bu tarihin dönemine yazılır (girilene kadar teklif tarihi kullanılır).",
        "error_quote_date_conflict": "❌ Teklif Durumu “Teklif verilmedi” — Teklif Tarihi giremezsiniz. Teklif Tarihini boşaltın veya Teklif Durumunu değiştirin.",
        "error_quote_date_required": "❌ Teklif Durumu “Teklif verildi” — Teklif Tarihi zorunludur.",
        "quotation_number": "🔢 Teklif Numarası",
        "category": "🏷️ Kategori",
        "category_other": "✏️ Diğer kategori ('Diğer' seçtiyseniz buraya yazın)",
        "error_category_other": "❌ 'Diğer' seçtiniz — lütfen kategoriyi yazın.",
        "client_firm": "🏢 Müşteri Firma",
        "sector": "🏭 Sektör",
        "region": "🌍 Bölge",
        "country": "🗺️ Ülke (sadece Yurt Dışı ise)",
        "requester": "👤 Talep Eden",
        "phone": "📞 Telefon",
        "email": "📧 E-posta",
        "source": "📡 Kaynak",
        "request_summary": "📝 Teklif Adı",
        "job_status": "🔥 İş Durumu",
        "expected_close_date": "📅 Tahmini Kapanış Tarihi",
        "quote_status": "📋 Teklif Durumu",
        "result_status": "✅ Sonuç Durumu",
        "cost_value": "🧾 Maliyet Değeri",
        "sale_value": "💶 Satış Değeri",
        "currency": "💱 Para Birimi",
        "file_location": "📁 Dosya Konumu",
        "notes": "📌 Notlar",
        "deadline_date": "⏰ Yanıt Son Tarihi (isteğe bağlı)",
        "save": "💾 Satışı Kaydet",
        "success": "✅ Satış başarıyla kaydedildi:",
        "error_required": "❌ Teklif Numarası, Müşteri Firma ve Talep Eden zorunludur!",
        "error_duplicate": "❌ '{q}' teklif numaralı bir kayıt zaten var. Tekrar kaydedilmedi. Değiştirmek için Satışlar listesinden açın. Yeni bir kayıt için farklı bir teklif numarası kullanın.",
        "error_save": "❌ Satış kaydedilirken hata:",
        "adding_for": "Satış ekleniyor:",
    }
}

def show_crm_form(role="salesperson", full_name=None, lang="EN"):
    T = TRANSLATIONS[lang]
    st.subheader(T["title"])

    # Each successful save bumps this generation counter, and every widget key
    # below is suffixed with it (_suf). A new generation = a brand-new set of
    # widgets, which is Streamlit's reliable way to truly RESET a form after save
    # — deleting session_state keys leaves stale widget state in the browser, so
    # the form looked "still filled" afterwards. Within one generation the keys
    # stay stable, so a language switch still preserves whatever's typed.
    gen = st.session_state.get("_dealform_gen", 0)
    _suf = f"_{gen}"
    # Drop widget state left over from previous generations (no longer rendered).
    for _k in [k for k in list(st.session_state) if k.startswith("df_") and not k.endswith(_suf)]:
        del st.session_state[_k]
    _saved_msg = st.session_state.pop("_dealform_msg", None)
    if _saved_msg:
        st.success(_saved_msg)

    # Returning-customer auto-fill. Placed OUTSIDE the form so selecting a
    # company triggers a rerun and the form re-renders with that firm's info.
    try:
        profiles = get_latest_company_info()
    except Exception:
        profiles = {}

    # No "new company" option in the list — the picker shows a greyed placeholder
    # (index=None) until a returning customer is chosen, so "— New / not listed —"
    # doesn't sit in the box by default. Leaving it on the placeholder == a new
    # company. None is the "no selection" value (language-independent, so an EN/TR
    # switch can't desync it).
    company_choices = sorted(profiles.keys())
    chosen_company = st.selectbox(
        T["returning_customer"], company_choices, index=None,
        placeholder=T["new_company"], key=f"df_company{_suf}")

    # Seed the (keyed) form fields when the chosen company CHANGES. This runs
    # before the widgets are created — the only point Streamlit allows writing
    # their session_state. Because the keys are stable, every entered value then
    # persists across a language switch (the bug we're fixing).
    # Only treat the choice as a real company if it's actually a known one —
    # anything else (the placeholder/None, or a browser-desync artifact) is "new",
    # never a phantom company name.
    # Streamlit discards a widget's state when it isn't rendered (e.g. you switch to
    # All Requests and back), which would make these keyed selectboxes fall back to
    # their FIRST option (İLBANK / Yurt İçi). Re-assert a blank default every render
    # so a discarded key always comes back as the placeholder. setdefault never
    # overwrites a value the user (or the prefill below) actually set.
    for _fk in (f"df_sector{_suf}", f"df_region{_suf}", f"df_country{_suf}"):
        st.session_state.setdefault(_fk, None)

    real_company = chosen_company if chosen_company in profiles else None
    # Seed on the FIRST render of this generation too (df_prev_company not set yet),
    # not only when the company changes.
    _prevk = f"df_prev_company{_suf}"
    if _prevk not in st.session_state or chosen_company != st.session_state[_prevk]:
        st.session_state[_prevk] = chosen_company
        pf = profiles.get(real_company or "", {})
        st.session_state[f"df_client_firm{_suf}"] = real_company or ""
        st.session_state[f"df_requester{_suf}"] = pf.get("requester") or ""
        st.session_state[f"df_phone{_suf}"] = pf.get("phone") or ""
        st.session_state[f"df_email{_suf}"] = pf.get("email") or ""
        st.session_state[f"df_sector{_suf}"] = pf.get("sector") if pf.get("sector") in SECTOR_OPTIONS else None
        st.session_state[f"df_region{_suf}"] = pf.get("region") if pf.get("region") in REGION_OPTIONS else None
        st.session_state[f"df_country{_suf}"] = pf.get("country") if pf.get("country") in COUNTRY_OPTIONS else None

    st.caption(T["req_note"])

    def _req(key):
        return T[key] + " *"

    with st.form(f"deal_form{_suf}", clear_on_submit=False):
        col1, col2 = st.columns(2)

        with col1:
            # Everyone — including managers/admin — can only create deals under
            # their own name. No reassigning to another salesperson.
            salesperson = full_name
            st.info(f"{T['adding_for']} **{full_name}**")

            quotation_number_input = st.text_input(
                _req("quotation_number"), value=quotation_prefix(full_name),
                max_chars=50, key=f"df_quotation{_suf}")
            category = st.selectbox(_req("category"), CATEGORY_OPTIONS, index=None,
                                    placeholder=T["choose"], key=f"df_category{_suf}")
            category_other = st.text_input(T["category_other"], max_chars=50, key=f"df_category_other{_suf}")
            request_date = st.date_input(_req("request_date"), value=None, key=f"df_request_date{_suf}")
            deadline_date = st.date_input(T["deadline_date"], value=None, key=f"df_deadline_date{_suf}")
            # Prefill fields (firm/sector/region/country/requester/phone/email):
            # keyed only, seeded above — no value=/index= (would clash with the
            # session_state the returning-customer prefill writes).
            client_firm = st.text_input(_req("client_firm"), max_chars=200, key=f"df_client_firm{_suf}")
            sector = st.selectbox(_req("sector"), SECTOR_OPTIONS, placeholder=T["choose"], key=f"df_sector{_suf}")
            region = st.selectbox(_req("region"), REGION_OPTIONS, placeholder=T["choose"], key=f"df_region{_suf}")
            country = st.selectbox(T["country"], COUNTRY_OPTIONS, placeholder=T["choose"], key=f"df_country{_suf}")
            requester = st.text_input(_req("requester"), max_chars=100, key=f"df_requester{_suf}")
            phone = st.text_input(T["phone"], max_chars=30, key=f"df_phone{_suf}")
            email = st.text_input(T["email"], max_chars=150, key=f"df_email{_suf}")
            st.caption(T["phone_email_hint"])
            source = st.selectbox(T["source"], SOURCE_OPTIONS, index=None, placeholder=T["choose"], key=f"df_source{_suf}")

        with col2:
            request_summary = st.text_area(T["request_summary"], max_chars=1000, key=f"df_request_summary{_suf}")
            job_status = st.selectbox(_req("job_status"), JOB_STATUS_OPTIONS, index=None, placeholder=T["choose"], key=f"df_job_status{_suf}")
            expected_close_date = st.date_input(T["expected_close_date"], value=None, key=f"df_expected_close_date{_suf}")
            quote_status = st.selectbox(_req("quote_status"), ["Teklif verildi", "Teklif verilmedi"], index=None, placeholder=T["choose"], key=f"df_quote_status{_suf}")
            quote_date = st.date_input(T["quote_date"], value=None, key=f"df_quote_date{_suf}")
            st.caption(T["quote_date_hint"])
            result_status = st.selectbox(_req("result_status"), STATUS_OPTIONS, index=None, placeholder=T["choose"], key=f"df_result_status{_suf}")
            contract_date = st.date_input(T["contract_date"], value=None, key=f"df_contract_date{_suf}")
            st.caption(T["contract_date_hint"])
            cost_value = st.number_input(T["cost_value"], min_value=0.0, step=100.0, value=None, key=f"df_cost_value{_suf}")
            sale_value = st.number_input(T["sale_value"], min_value=0.0, step=100.0, value=None, key=f"df_sale_value{_suf}")
            currency = st.selectbox(T["currency"], CURRENCY_OPTIONS, index=None, placeholder=T["choose"], key=f"df_currency{_suf}")
            file_location = st.text_input(T["file_location"], max_chars=500, key=f"df_file_location{_suf}")
            notes = st.text_area(T["notes"], max_chars=2000, key=f"df_notes{_suf}")

        submitted = st.form_submit_button(T["save"])

        if submitted:
            # Mandatory fields — collect any that are missing and name them
            checks = [
                (not salesperson, T["salesperson"]),
                (not quotation_number_input.strip(), T["quotation_number"]),
                (category is None, T["category"]),
                (request_date is None, T["request_date"]),
                (quote_status == "Teklif verildi" and quote_date is None, T["quote_date"]),
                (not (client_firm or "").strip(), T["client_firm"]),
                (sector is None, T["sector"]),
                (region is None, T["region"]),
                (region == "Yurt Dışı" and country in (None, "—"), T["country"]),
                (not (requester or "").strip(), T["requester"]),
                (job_status is None, T["job_status"]),
                (quote_status is None, T["quote_status"]),
                (result_status is None, T["result_status"]),
            ]
            missing = [label for bad, label in checks if bad]
            if missing:
                st.error(T["error_missing"] + " " + ", ".join(missing))
                return

            # At least one of phone / email
            if not ((phone or "").strip() or (email or "").strip()):
                st.error(T["error_phone_email"])
                return

            # Proposal not sent → there must be NO quote date
            if quote_status == "Teklif verilmedi" and quote_date is not None:
                st.error(T["error_quote_date_conflict"])
                return

            # "Diğer" (Other) → use the typed category instead
            if category == "Diğer":
                if not category_other.strip():
                    st.error(T["error_category_other"])
                    return
                category = category_other.strip()

            # Sale and cost share one currency; convert each to EUR when present.
            currency_norm = CURRENCY_NORMALIZE.get(str(currency).strip().upper(), currency) if currency else None
            rates = get_exchange_rates() if (currency and (sale_value is not None or cost_value is not None)) else None
            sale_value_eur = convert_to_eur(sale_value, currency, rates) if (currency and sale_value is not None) else None
            cost_value_eur = convert_to_eur(cost_value, currency, rates) if (currency and cost_value is not None) else None

            deal = {
                "quotation_number": quotation_number_input.strip(),
                "category": category,
                "salesperson": salesperson,
                "request_date": request_date,
                "quote_date": quote_date,
                "contract_date": contract_date,
                "client_firm": client_firm,
                "sector": sector,
                "region": region,
                "country": country if (region == "Yurt Dışı" and country not in (None, "—")) else None,
                "requester": requester,
                "phone": phone,
                "email": email,
                "source": source,
                "request_summary": request_summary,
                "job_status": job_status,
                "expected_close_date": expected_close_date,
                "deadline_date": deadline_date,
                "quote_status": quote_status,
                "result_status": result_status,
                "sale_value": sale_value,
                "currency": currency_norm,
                "sale_value_eur": sale_value_eur,
                "cost_value": cost_value,
                "cost_value_eur": cost_value_eur,
                "file_location": file_location,
                "notes": notes,
            }

            # Block duplicate / reused quotation numbers. Stops the "clicked
            # Save several times" duplicates AND reusing a number that already
            # belongs to another deal. To change a saved deal, edit it from the
            # Deals list instead.
            if deal_exists(quotation_number_input.strip()):
                st.error(T["error_duplicate"].format(q=quotation_number_input.strip()))
                return

            try:
                insert_deal(deal)
            except Exception as e:
                st.error(f"{T['error_save']} {e}")
                return

            # Carry the success message across the rerun, then bump the form
            # generation so the next render builds a brand-new (empty) set of
            # widgets — a genuinely clean page for the next deal.
            st.session_state["_dealform_msg"] = (
                f"{T['success']} {salesperson} — **{quotation_number_input.strip()}**")
            st.session_state["_dealform_gen"] = gen + 1
            st.rerun()