from core.audit import audit

from .models import Vacancy, VacancyApplication


def on_invitation_accepted(inv, account):
    app = VacancyApplication.objects.filter(vacancy_id=inv.vacancy_id, profile__account=account).first()
    if app:
        app.status = "ACCEPTED"
        app.save(update_fields=["status", "updated_at"])
    v = Vacancy.objects.filter(pk=inv.vacancy_id).first()
    if v:
        accepted = VacancyApplication.objects.filter(vacancy=v, status="ACCEPTED").count()
        if accepted >= v.positions_count and v.status == "OPEN":
            v.status = "FILLED"
            v.save(update_fields=["status", "updated_at"])
            audit("vacancy.filled", school=v.school_id, obj=v)


def suggestion_score(profile, vacancy):
    score = 0
    vs = {s.lower() for s in vacancy.subjects}
    score += 3 * len(vs & {s.lower() for s in profile.subjects})
    if vacancy.level and vacancy.level.lower() in [l.lower() for l in profile.levels]:
        score += 2
    if vacancy.state and vacancy.state.lower() == profile.state.lower():
        score += 2
    elif profile.willing_to_relocate:
        score += 1
    if profile.verified:
        score += 1
    return score
