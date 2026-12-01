"""Role templates copied into every school at approval. Schools may edit or add roles.
Codenames: module.resource.action. Resources are the registry resources (see docs/PERMISSIONS_MATRIX.md)."""
VIEW = ["view"]

ROLE_TEMPLATES = {
    "principal": {"name": "Principal", "permissions": {"*": "school"}},
    "school_admin": {"name": "School Admin", "permissions": {
        "*": "school", "!payroll.*": "school", "!health.*": "school", "!discipline.*": "school",
        "health.alert.view": "school", "discipline.case.view": "school"}},
    "portal_admin": {"name": "Portal Admin", "permissions": {
        "family.*": "school", "communication.*": "school", "students.student.view": "school",
        "foundation.*.view": "school"}},
    "hod": {"name": "Head of Department", "permissions": {
        "students.student.view": "department", "classes.*": "department", "curriculum.*": "department",
        "lessons.*": "department", "attendance.*": "department", "assessment.*": "department",
        "results.*.view": "department", "results.*.approve": "department", "timetable.*.view": "department",
        "assignments.*": "department", "communication.*.view": "department"}},
    "teacher": {"name": "Teacher", "permissions": {
        "students.student.view": "assigned_classes", "classes.*.view": "assigned_classes",
        "curriculum.*.view": "assigned_classes", "lessons.*": "assigned_classes", "hifz.*": "assigned_classes",
        "attendance.*": "assigned_classes", "timetable.*.view": "school", "assignments.*": "assigned_classes",
        "assessment.*": "assigned_classes", "results.*.view": "assigned_classes", "results.*.create": "assigned_classes",
        "results.*.update": "assigned_classes", "communication.*": "assigned_classes", "events.*.view": "school",
        "library.*.view": "school", "lms.*": "assigned_classes", "community.*": "school", "ai.use": "school",
        "health.alert.view": "assigned_classes", "documents.*.view": "own"}},
    "class_teacher": {"name": "Class Teacher", "permissions": {
        "students.student.view": "assigned_classes", "students.student.update": "assigned_classes",
        "attendance.*": "assigned_classes", "results.*": "assigned_classes", "reports.*": "assigned_classes",
        "lessons.*": "assigned_classes", "communication.*": "assigned_classes", "discipline.case.create": "assigned_classes",
        "health.alert.view": "assigned_classes", "ai.use": "school"}},
    "accountant": {"name": "Accountant", "permissions": {
        "fees.*": "school", "sales.*": "school", "payroll.*": "school", "inventory.*.view": "school",
        "students.student.view": "school", "documents.*.view": "school", "reports.*.view": "school",
        "analytics.finance.view": "school", "ai.use": "school"}},
    "registrar": {"name": "Registrar", "permissions": {
        "admissions.*": "school", "students.*": "school", "family.*": "school", "documents.*": "school",
        "reports.*": "school", "classes.*.view": "school"}},
    "librarian": {"name": "Librarian", "permissions": {"library.*": "school", "students.student.view": "school"}},
    "store_keeper": {"name": "Store Keeper", "permissions": {"inventory.*": "school", "sales.*": "school", "assets.*.view": "school"}},
    "nurse": {"name": "Nurse / Health Officer", "permissions": {"health.*": "school", "students.student.view": "school"}},
    "transport_officer": {"name": "Transport Officer", "permissions": {"transport.*": "school", "assets.*.view": "school",
                                                                       "students.student.view": "school"}},
    "safeguarding_officer": {"name": "Safeguarding Officer", "permissions": {"discipline.*": "school", "students.student.view": "school"}},
    "content_manager": {"name": "Content Manager", "permissions": {"lms.*": "school", "curriculum.*": "school", "library.*": "school"}},
    "staff": {"name": "Staff", "permissions": {"communication.*.view": "school", "events.*.view": "school", "documents.*.view": "own"}},
    "parent": {"name": "Parent / Guardian", "permissions": {
        "students.student.view": "own_children", "attendance.*.view": "own_children", "results.*.view": "own_children",
        "fees.*.view": "own_children", "fees.payment.create": "own_children", "assignments.*.view": "own_children",
        "timetable.*.view": "school", "communication.*": "own_children", "events.*.view": "school",
        "transport.*.view": "own_children", "family.*.view": "own_children", "community.*": "school",
        "lessons.*.view": "own_children", "reports.*.view": "own_children", "ai.use": "own_children"}},
    "student": {"name": "Student", "permissions": {
        "students.student.view": "own", "attendance.*.view": "own", "results.*.view": "own", "assignments.*": "own",
        "timetable.*.view": "school", "lessons.*.view": "own", "lms.*": "own", "library.*.view": "school",
        "events.*.view": "school", "community.*.view": "school", "ai.use": "own"}},
}

INVITABLE_ROLES = {"principal", "school_admin", "portal_admin", "hod", "teacher", "class_teacher", "accountant",
                   "registrar", "librarian", "store_keeper", "nurse", "transport_officer", "safeguarding_officer",
                   "content_manager", "staff"}


def seed_roles(school):
    from .models import Role
    out = {}
    for key, tpl in ROLE_TEMPLATES.items():
        out[key], _ = Role.all_tenants.get_or_create(
            school=school, key=key, defaults={"name": tpl["name"], "permissions": tpl["permissions"], "is_system": True})
    return out
