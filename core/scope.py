"""Record-level scopes: own | own_children | assigned_classes | department | school."""
from django.db.models import Q


def children_ids(user):
    from m09_family.models import StudentGuardian
    return list(StudentGuardian.objects.filter(guardian_account=user, state="LINKED").values_list("student_id", flat=True))


def own_student_ids(user):
    from m08_students.models import Student
    return list(Student.objects.filter(account=user).values_list("id", flat=True))


def assigned_class_ids(user, include_department=False):
    from m11_classes.models import SchoolClass
    from m12_curriculum.models import ClassSubject
    ids = set(SchoolClass.objects.filter(Q(class_teacher__account=user) | Q(assistant_teacher__account=user)).values_list("id", flat=True))
    ids |= set(ClassSubject.objects.filter(teacher__account=user).values_list("school_class_id", flat=True))
    if include_department:
        ids |= set(SchoolClass.objects.filter(department__head=user).values_list("id", flat=True))
    return ids


def apply_scope(qs, model, scope, user, scope_field):
    names = {f.name for f in model._meta.get_fields()}
    is_student = model.__name__ == "Student"
    if scope == "school":
        return qs
    if scope == "own":
        sid = own_student_ids(user)
        direct = bool(scope_field) and "__" not in scope_field and scope_field in names
        if is_student:
            return qs.filter(pk__in=sid)
        cond = Q(student_id__in=sid) if "student" in names else Q(pk__in=[])
        if direct:
            cond |= Q(**{scope_field: user})
        elif scope_field and "__" in scope_field:
            cond |= Q(**{scope_field: user})
        return qs.filter(cond)
    if scope == "own_children":
        cid = children_ids(user)
        if is_student:
            return qs.filter(pk__in=cid)
        if "student" in names:
            return qs.filter(student_id__in=cid)
        if scope_field and "__" not in scope_field and scope_field in names:
            return qs.filter(**{scope_field: user})
        return qs.none()
    if scope in ("assigned_classes", "department"):
        classes = assigned_class_ids(user, include_department=(scope == "department"))
        if is_student:
            return qs.filter(current_class_id__in=classes)
        if model.__name__ == "SchoolClass":
            return qs.filter(pk__in=classes)
        if "school_class" in names:
            return qs.filter(school_class_id__in=classes)
        if "student" in names:
            return qs.filter(student__current_class_id__in=classes)
        if scope_field and "__" not in scope_field and scope_field in names:
            return qs.filter(**{scope_field: user})
        if scope_field and "__" in scope_field:
            return qs.filter(**{scope_field: user})
        return qs.filter(created_by=user)
    return qs.none()


def ensure_class_access(request, school_class_id):
    """Teachers (scope assigned_classes/department) may only touch their own classes."""
    from .errors import forbidden
    scope = getattr(request, "scope", "school")
    if scope == "school" or getattr(request, "support_access", False):
        return
    if school_class_id is None or school_class_id not in assigned_class_ids(request.user, include_department=(scope == "department")):
        raise forbidden("This class is not assigned to you.")
