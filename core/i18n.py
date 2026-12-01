DEFAULTS = {
    "invitation.received": {"en": "You have been invited to join {school_name} as {role}.",
                            "ha": "An gayyace ka ka shiga {school_name} a matsayin {role}."},
    "invitation.accepted": {"en": "{name} accepted your invitation.", "ha": "{name} ya karɓi gayyatarka."},
    "invitation.declined": {"en": "{name} declined your invitation.", "ha": "{name} ya ƙi gayyatarka."},
    "school.approved": {"en": "Your school {school_name} has been approved.", "ha": "An amince da makarantarka {school_name}."},
    "school.rejected": {"en": "Your school application was not approved.", "ha": "Ba a amince da buƙatar makarantarka ba."},
    "school.needs_info": {"en": "More information is needed for your school application.",
                          "ha": "Ana buƙatar ƙarin bayani game da buƙatar makarantarka."},
    "password.reset": {"en": "Your password was reset by the platform owner. Change it after login.",
                       "ha": "Mai dandamali ya sake saita kalmar sirrinka. Ka canza ta bayan shiga."},
    "contact.revealed": {"en": "A school viewed your contact details.", "ha": "Wata makaranta ta duba bayanan tuntuɓarka."},
    "cv.opened": {"en": "A school opened your CV.", "ha": "Wata makaranta ta buɗe CV ɗinka."},
    "result.published": {"en": "{student}'s {term} result is now available.", "ha": "Sakamakon {student} na {term} ya fito."},
    "attendance.absent": {"en": "{student} was marked absent today.", "ha": "An rubuta cewa {student} bai halarta yau ba."},
    "fee.overdue": {"en": "Fee payment is overdue for {student}.", "ha": "Kuɗin makaranta na {student} ya wuce lokaci."},
    "confidential": {"en": "A confidential matter requires your attention.",
                     "ha": "Wani al'amari na sirri yana buƙatar kulawarka."},
    "emergency": {"en": "SCHOOL EMERGENCY: {message}", "ha": "GAGGAWA TA MAKARANTA: {message}"},
    "ai.unavailable": {"en": "The AI assistant is not configured.", "ha": "Ba a saita mataimakin AI ba."},
}


def t(key, lang="en", **kw):
    text = None
    try:
        from .models import Translation
        row = Translation.objects.filter(key=key, lang=lang).first()
        text = row.text if row else None
    except Exception:
        pass
    if text is None:
        entry = DEFAULTS.get(key, {})
        text = entry.get(lang) or entry.get("en") or key
    try:
        return text.format(**kw)
    except (KeyError, IndexError):
        return text
