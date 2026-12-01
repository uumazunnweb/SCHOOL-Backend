"""Declarative model spec for the table-driven modules. See gen_modules.py for the DSL.
Field tokens: name:c80 | t | i | d | dt | b | m(money kobo) | n | n? | j | l | f | x(encrypted) | acct | e(A|B|C) | fk(m08.Student) ; '!' = required."""


def M(name, fields, **o):
    return {"name": name, "fields": fields, "o": o}


def A(*s):
    return list(s)


ST_ENUM = "ACTIVE"
MODULES = {}

MODULES["m06_foundation"] = {"models": [
    M("Campus", "name:c120! code:c20 address:t phone:c25 is_main:b", search="name code"),
    M("AcademicSession", "name:c40! start_date:d end_date:d is_current:b", search="name", filters="is_current"),
    M("Term", "session:fk!(m06.AcademicSession) name:c40! start_date:d end_date:d resumption_date:d exam_start:d exam_end:d result_deadline:d publish_date:d fee_deadline:d is_current:b",
      search="name", filters="session is_current", tabs={"holidays": ("m06.Holiday", "term")}),
    M("Holiday", "term:fk(m06.Term) name:c120! start_date:d end_date:d"),
    M("Level", "name:c60! order:i campus:fk(m06.Campus)", search="name"),
    M("Department", "name:c100! code:c20 head:acct", search="name code"),
    M("House", "name:c60! color:c20 motto:c160"),
    M("Building", "name:c100! campus:fk(m06.Campus)"),
    M("Room", "name:c60! building:fk(m06.Building) capacity:i room_type:c40", search="name"),
    M("CalendarEntry", "title:c160! kind:c40 start_date:d! end_date:d all_day:b term:fk(m06.Term) description:t", search="title", filters="kind"),
    M("GradingSystem", "name:c80! is_default:b bands:l gpa_enabled:b config:j", doc="Grade scales used by the Result engine."),
    M("AttendanceRule", "name:c80! late_counts_as_present:b excused_counts_as_present:b statuses:l periods:l min_attendance_pct:n is_default:b config:j"),
    M("PromotionRule", "name:c80! criteria:j requires_approval:b min_attendance_pct:n min_average:n"),
    M("FeeRule", "name:c80! config:j"),
    M("ApprovalRule", "name:c80! resource:c80! steps:l enabled:b"),
    M("CustomField", "name:c80! resource:c80! field_type:c20 options:l required:b"),
    M("CustomStatus", "resource:c80! code:c40! label:c80 order:i"),
    M("MigrationJob", "source:c40 state:e(UPLOADED|MAPPED|VALIDATED|PREVIEWED|CONFIRMED|IMPORTED|FAILED) target:c60 file:f mapping:j report:j duplicates:l",
      wf={"UPLOADED": ["MAPPED", "FAILED"], "MAPPED": ["VALIDATED", "FAILED"], "VALIDATED": ["PREVIEWED", "MAPPED", "FAILED"],
          "PREVIEWED": ["CONFIRMED", "MAPPED"], "CONFIRMED": ["IMPORTED", "FAILED"], "IMPORTED": [], "FAILED": ["UPLOADED"]},
      act={"confirm": ("CONFIRMED", "approve")}),
    M("SchoolGroupLink", "name:c120! note:t", doc="Several schools under one group (platform group id lives on School.group_id)."),
]}

MODULES["m07_admissions"] = {"models": [
    M("AdmissionApplication", "application_no:c40 state:e(SUBMITTED|VALIDATED|DUPLICATE_REVIEW|SCREENING|APPROVED|REJECTED|ENROLLED) first_name:c80! last_name:c80! other_names:c80 dob:d gender:c10 class_applied:fk(m11.SchoolClass) session:fk(m06.AcademicSession) parent_name:c120 parent_phone:c25 parent_email:c120 address:t previous_school:c160 documents:l duplicate_hints:l screening_score:n? decision_reason:t student:fk(m08.Student) source:c20",
      search="application_no first_name last_name parent_phone", filters="state class_applied session", title="application_no", auto={"application_no": "application_no"},
      wf={"SUBMITTED": ["VALIDATED", "REJECTED"], "VALIDATED": ["DUPLICATE_REVIEW", "SCREENING", "REJECTED"], "DUPLICATE_REVIEW": ["SCREENING", "REJECTED"],
          "SCREENING": ["APPROVED", "REJECTED"], "APPROVED": ["ENROLLED"], "REJECTED": ["SUBMITTED"], "ENROLLED": []},
      act={"validate": ("VALIDATED", "update"), "screen": ("SCREENING", "update"), "approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")},
      tabs={"screening": ("m07.ScreeningResult", "application"), "interviews": ("m07.Interview", "application")},
      stats={"pending_review": {"state": "VALIDATED"}, "approved": {"state": "APPROVED"}, "screening": {"state": "SCREENING"}}),
    M("EntranceExam", "name:c120! date:d max_score:n pass_mark:n class_level:fk(m06.Level)"),
    M("ScreeningResult", "application:fk!(m07.AdmissionApplication) kind:c40 score:n? notes:t exam:fk(m07.EntranceExam)"),
    M("Interview", "application:fk!(m07.AdmissionApplication) scheduled_at:dt interviewer:acct notes:t outcome:c40"),
]}

MODULES["m08_students"] = {"models": [
    M("Student", "student_id:c40 admission_no:c60 first_name:c80! last_name:c80! other_names:c80 dob:d gender:c10 photo:f state_of_origin:c60 religion:c40 address:t current_class:fk(m11.SchoolClass) lifecycle:e(ENROLLED|APPLICANT|SUSPENDED|TRANSFERRED|WITHDRAWN|GRADUATED) admitted_on:d has_medical_alert:b qr_token:c64 previous_school:c160 phone:c25 account:acct",
      search="first_name last_name student_id admission_no", filters="lifecycle current_class gender", title="student_id",
      auto={"student_id": "student_id", "admission_no": "admission_no"}, label="Student", scope="account",
      stats={"enrolled": {"lifecycle": "ENROLLED"}, "suspended": {"lifecycle": "SUSPENDED"}, "graduated": {"lifecycle": "GRADUATED"}, "medical_alerts": {"has_medical_alert": True}},
      tabs={"enrollments": ("m08.Enrollment", "student"), "attendance": ("m15.AttendanceRecord", "student"), "results": ("m19.SubjectResult", "student"),
            "fees": ("m21.Invoice", "student"), "documents": ("m26.Document", "student"), "hifz": ("m14.HifzRecord", "student"),
            "timeline": ("m08.StudentTimelineEvent", "student"), "guardians": ("m09.StudentGuardian", "student"), "cases_count": ("m32.Case", "student"),
            "assignments": ("m17.Submission", "student"), "library": ("m29.LibraryMember", "student")}),
    M("Enrollment", "student:fk!(m08.Student) session:fk(m06.AcademicSession) school_class:fk(m11.SchoolClass) enrolled_on:d state:e(ACTIVE|PROMOTED|REPEATED|TRANSFERRED|WITHDRAWN|GRADUATED)", filters="student session school_class state"),
    M("StudentTransfer", "student:fk!(m08.Student) direction:e(OUT|IN) other_school:c160 reason:t state:e(REQUESTED|CLEARANCE|APPROVED|COMPLETED|REJECTED) clearance:j",
      wf={"REQUESTED": ["CLEARANCE", "REJECTED"], "CLEARANCE": ["APPROVED", "REJECTED"], "APPROVED": ["COMPLETED"], "REJECTED": [], "COMPLETED": []},
      act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "complete": ("COMPLETED", "approve")}),
    M("StudentTimelineEvent", "student:fk!(m08.Student) kind:c40 note:t occurred_at:dt", filters="student kind"),
    M("DuplicateStudentSuspect", "student_a:fk!(m08.Student) student_b:fk!(m08.Student) score:n state:e(OPEN|CONFIRMED_DUPLICATE|DISMISSED)",
      wf={"OPEN": ["CONFIRMED_DUPLICATE", "DISMISSED"], "CONFIRMED_DUPLICATE": [], "DISMISSED": []}),
    M("StudentSuspension", "student:fk!(m08.Student) reason:t start_date:d end_date:d state:e(PROPOSED|APPROVED|ACTIVE|ENDED|REVOKED) approved_by:acct",
      wf={"PROPOSED": ["APPROVED", "REVOKED"], "APPROVED": ["ACTIVE", "REVOKED"], "ACTIVE": ["ENDED", "REVOKED"], "ENDED": [], "REVOKED": []},
      act={"approve": ("APPROVED", "approve"), "activate": ("ACTIVE", "approve"), "end": ("ENDED", "approve")}),
    M("GraduationRecord", "student:fk!(m08.Student) session:fk(m06.AcademicSession) graduated_on:d certificate_no:c60"),
]}

MODULES["m09_family"] = {"models": [
    M("Family", "name:c160! primary_account:acct note:t", plat=True, doc="Platform-level family account (no school_id)."),
    M("FamilyMember", "family:fk!(m09.Family) account:acct full_name:c160 relationship:e(FATHER|MOTHER|GUARDIAN|STEP_PARENT|GRANDPARENT|CAREGIVER|OTHER) phone:c25 is_primary:b", plat=True),
    M("StudentGuardian", "student:fk!(m08.Student) guardian_account:acct family_member:c36 relationship:e(FATHER|MOTHER|GUARDIAN|STEP_PARENT|GRANDPARENT|CAREGIVER|EMERGENCY_CONTACT|OTHER) permissions:j state:e(PENDING|LINKED|REJECTED|REMOVED) is_primary:b verified_by:acct",
      search="relationship", filters="student state guardian_account", scope="guardian_account",
      wf={"PENDING": ["LINKED", "REJECTED"], "LINKED": ["REMOVED"], "REJECTED": ["PENDING"], "REMOVED": ["PENDING"]},
      act={"approve": ("LINKED", "approve"), "reject": ("REJECTED", "approve"), "remove": ("REMOVED", "update")}),
    M("LinkRequest", "student:fk(m08.Student) requester:acct relationship:c40 student_ref:c80 school_code:c10 state:e(SUBMITTED|OTP_VERIFIED|MATCHED|NEEDS_SCHOOL_REVIEW|APPROVED|REJECTED) match_fields:j note:t",
      wf={"SUBMITTED": ["OTP_VERIFIED", "MATCHED", "NEEDS_SCHOOL_REVIEW", "REJECTED"], "OTP_VERIFIED": ["MATCHED", "NEEDS_SCHOOL_REVIEW"], "MATCHED": ["NEEDS_SCHOOL_REVIEW", "APPROVED"],
          "NEEDS_SCHOOL_REVIEW": ["APPROVED", "REJECTED"], "APPROVED": [], "REJECTED": ["SUBMITTED"]},
      act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
    M("FamilyLinkToken", "student:fk!(m08.Student) token_hash:c64 expires_at:dt used_at:dt created_by_account:acct", doc="One-time QR family-link token."),
    M("LinkHistory", "student:fk(m08.Student) family_account:acct event:c60 detail:j", doc="School-private link history."),
    M("RelationshipDispute", "student:fk!(m08.Student) claimant_a:acct claimant_b:acct state:e(OPEN|UNDER_REVIEW|RESOLVED) resolution:t",
      wf={"OPEN": ["UNDER_REVIEW"], "UNDER_REVIEW": ["RESOLVED"], "RESOLVED": []}, act={"resolve": ("RESOLVED", "approve")}),
    M("PortalAccess", "account:acct! portal_enabled:b parent_access:b student_access:b level:e(ACTIVE|RESTRICTED|SUSPENDED|ARCHIVED) reason:t suspended_until:dt requires_admin_approval:b total_suspensions:i total_restorations:i last_suspended_at:dt last_restored_at:dt restricted_features:l",
      filters="level account", search="reason", doc="Per-school access of a platform account. School-private."),
    M("PortalAccessEvent", "access:fk!(m09.PortalAccess) account:acct action:e(SUSPENDED|RESTRICTED|RESTORED|ARCHIVED|AUTO_EXPIRED) reason:t duration_days:i start_at:dt end_at:dt acted_by:acct restore_reason:t", doc="Private suspension / restoration history."),
    M("PortalSettings", "portal_on:b parent_access_on:b student_access_on:b messaging_on:b payments_on:b results_on:b attendance_on:b", doc="School-level portal switches."),
]}

MODULES["m10_staff"] = {"models": [
    M("StaffRecord", "staff_no:c60 account:acct full_name:c160! position:c100 department:fk(m06.Department) campus:fk(m06.Campus) employment_type:e(FULL_TIME|PART_TIME|TEMPORARY|CONTRACT) state:e(PENDING|ACTIVE|ON_LEAVE|SUSPENDED|EXITED) hired_on:d contract_end:d qualifications:l phone:c25 email:c120 photo:f is_teacher:b",
      search="full_name staff_no position", filters="state department is_teacher employment_type", title="full_name", auto={"staff_no": "staff_no"}, scope="account",
      wf={"PENDING": ["ACTIVE", "EXITED"], "ACTIVE": ["ON_LEAVE", "SUSPENDED", "EXITED"], "ON_LEAVE": ["ACTIVE", "EXITED"], "SUSPENDED": ["ACTIVE", "EXITED"], "EXITED": []},
      act={"activate": ("ACTIVE", "approve"), "exit": ("EXITED", "approve"), "suspend": ("SUSPENDED", "approve")},
      stats={"active": {"state": "ACTIVE"}, "pending": {"state": "PENDING"}, "on_leave": {"state": "ON_LEAVE"}},
      tabs={"documents": ("m10.StaffDocument", "staff"), "history": ("m10.EmploymentHistory", "staff"), "leave": ("m10.LeaveRequest", "staff"),
            "assignments": ("m10.TeacherAssignment", "staff"), "reviews": ("m10.PerformanceReview", "staff")}),
    M("EmploymentHistory", "staff:fk!(m10.StaffRecord) title:c120 start_date:d end_date:d note:t"),
    M("StaffDocument", "staff:fk!(m10.StaffRecord) doc_type:c60 title:c160 file:f expires_on:d verified:b", filters="staff doc_type verified"),
    M("LeaveType", "name:c80! days_per_year:i paid:b"),
    M("LeaveRequest", "staff:fk!(m10.StaffRecord) leave_type:fk(m10.LeaveType) start_date:d! end_date:d! reason:t state:e(PENDING|APPROVED|REJECTED|CANCELLED) decided_by:acct",
      wf={"PENDING": ["APPROVED", "REJECTED", "CANCELLED"], "APPROVED": ["CANCELLED"], "REJECTED": [], "CANCELLED": []},
      act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "cancel": ("CANCELLED", "update")}, filters="staff state"),
    M("LeaveBalance", "staff:fk!(m10.StaffRecord) leave_type:fk(m10.LeaveType) year:i entitled:n used:n"),
    M("TeacherAssignment", "staff:fk!(m10.StaffRecord) school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) session:fk(m06.AcademicSession) term:fk(m06.Term)", filters="staff school_class subject term"),
    M("SubstituteAssignment", "original:fk(m10.StaffRecord) substitute:fk(m10.StaffRecord) date:d lesson_ref:c36 reason:t"),
    M("StaffTask", "staff:fk(m10.StaffRecord) title:c200! due_date:d state:e(OPEN|DONE|CANCELLED)"),
    M("PerformanceReview", "staff:fk!(m10.StaffRecord) period:c40 rating:n? notes:x reviewer:acct", sens={"notes": "hr.performance_review.view"}),
    M("CpdRecord", "staff:fk!(m10.StaffRecord) title:c200! provider:c120 completed_on:d hours:n file:f"),
]}

MODULES["m11_classes"] = {"models": [
    M("SchoolClass", "name:c80! level:fk(m06.Level) section:c20 session:fk(m06.AcademicSession) campus:fk(m06.Campus) room:fk(m06.Room) class_teacher:fk(m10.StaffRecord) assistant_teacher:fk(m10.StaffRecord) capacity:i department:fk(m06.Department)",
      search="name section", filters="level session campus class_teacher", label="Class", title="name",
      stats={"without_teacher": {"class_teacher__isnull": True}}, scope="class_teacher__account",
      tabs={"students": ("m08.Student", "current_class"), "subjects": ("m12.ClassSubject", "school_class"), "lessons": ("m13.Lesson", "school_class"),
            "timetable": ("m16.TimetableSlot", "school_class"), "assignments": ("m17.Assignment", "school_class"), "assessments": ("m18.Assessment", "school_class"),
            "results": ("m19.ResultSheet", "school_class")}),
    M("ClassGroup", "name:c120! purpose:c160 kind:e(CUSTOM|HIFZ|TAJWEED|QURAN|COMPETITION|REMEDIAL|SPECIAL|UMMUHAT) teacher:fk(m10.StaffRecord) session:fk(m06.AcademicSession)",
      search="name purpose", filters="kind teacher", tabs={"members": ("m11.GroupMember", "group")}),
    M("GroupMember", "group:fk!(m11.ClassGroup) student:fk(m08.Student) account:acct joined_on:d", filters="group student"),
]}

MODULES["m12_curriculum"] = {"models": [
    M("Subject", "name:c160! code:c30 kind:e(SUBJECT|BOOK|COURSE|PROGRAM|CUSTOM) department:fk(m06.Department) description:t max_score:n pass_mark:n credit:n result_rule:fk(m19.ResultRule) author:c120",
      search="name code", filters="kind department", label="Subject / Book", stats={"books": {"kind": "BOOK"}, "subjects": {"kind": "SUBJECT"}},
      tabs={"chapters": ("m12.Chapter", "subject"), "classes": ("m12.ClassSubject", "subject"), "lessons": ("m13.Lesson", "subject"), "assessments": ("m18.Assessment", "subject")}),
    M("ClassSubject", "school_class:fk!(m11.SchoolClass) subject:fk!(m12.Subject) teacher:fk(m10.StaffRecord) session:fk(m06.AcademicSession) term:fk(m06.Term) periods_per_week:i",
      filters="school_class subject teacher term", scope="teacher__account"),
    M("Chapter", "subject:fk!(m12.Subject) title:c200! order:i description:t", filters="subject"),
    M("Topic", "chapter:fk!(m12.Chapter) title:c200! order:i objectives:t pages:c40", filters="chapter"),
    M("LearningObjective", "topic:fk!(m12.Topic) text:t"),
    M("CurriculumProgress", "class_subject:fk!(m12.ClassSubject) topic:fk(m12.Topic) state:e(NOT_STARTED|IN_PROGRESS|COMPLETED|SKIPPED|RESCHEDULED) updated_by:acct",
      filters="class_subject topic state", sync=True),
    M("CurriculumImport", "source:c40 file:f state:e(UPLOADED|MAPPED|IMPORTED|FAILED) report:j"),
]}

MODULES["m13_lessons"] = {"models": [
    M("Lesson", "school_class:fk!(m11.SchoolClass) subject:fk(m12.Subject) topic:fk(m12.Topic) teacher:fk(m10.StaffRecord) date:d! start_time:c10 pages:c60 notes:t homework:t state:e(PENDING_RECORD|SCHEDULED|COMPLETED|CANCELLED|RESCHEDULED) cancel_reason:t transcript:t summary:t source:c20 present_count:i absent_count:i",
      search="notes pages", filters="school_class subject teacher state date", sync=True, title="date", scope="teacher__account",
      wf={"PENDING_RECORD": ["COMPLETED", "CANCELLED", "RESCHEDULED"], "SCHEDULED": ["COMPLETED", "CANCELLED", "RESCHEDULED"], "COMPLETED": [], "CANCELLED": [], "RESCHEDULED": ["SCHEDULED", "COMPLETED"]},
      act={"complete": ("COMPLETED", "update"), "cancel": ("CANCELLED", "update"), "reschedule": ("RESCHEDULED", "update")},
      stats={"completed": {"state": "COMPLETED"}, "pending_records": {"state": "PENDING_RECORD"}, "cancelled": {"state": "CANCELLED"}},
      tabs={"audio": ("m13.LessonAudio", "lesson"), "attendance": ("m15.AttendanceSession", "lesson"), "assignments": ("m17.Assignment", "lesson")}),
    M("LessonAudio", "lesson:fk!(m13.Lesson) file:f! duration_s:i purpose:e(CLASS|STUDENT) student:fk(m08.Student) visibility:e(STAFF|PARENTS|STUDENTS) allow_download:b expires_at:dt transcript_status:e(NONE|QUEUED|DONE|FAILED) transcript:t summary:t recorded_by:acct",
      filters="lesson purpose visibility", doc="Lesson audio. Separate from Hifz audio by design."),
    M("LessonVoiceEntry", "transcript:t! parsed:j state:e(PROPOSED|CONFIRMED|DISCARDED) lesson:fk(m13.Lesson)",
      wf={"PROPOSED": ["CONFIRMED", "DISCARDED"], "CONFIRMED": [], "DISCARDED": []}),
]}

MODULES["m14_hifz"] = {"models": [
    M("HifzTarget", "name:c120! unit:e(AYAT|PAGES|LINES|JUZ) daily_target:n school_class:fk(m11.SchoolClass) group:fk(m11.ClassGroup) student:fk(m08.Student) active:b"),
    M("HifzSession", "date:d! teacher:fk(m10.StaffRecord) school_class:fk(m11.SchoolClass) group:fk(m11.ClassGroup) session_type:c40 state:e(OPEN|COMPLETED)",
      filters="date teacher group", sync=True, tabs={"records": ("m14.HifzRecord", "session")}),
    M("HifzRecord", "student:fk!(m08.Student) session:fk(m14.HifzSession) teacher:fk(m10.StaffRecord) date:d! kind:e(NEW|REVISION|SABQI|SABQI_NEAR|MANZIL) surah:c80 start_ayah:i end_ayah:i start_page:i end_page:i juz:i score:n? max_score:n errors:i mistakes:l outcome:e(PASSED|PARTIAL|REVISION|ABSENT) notes:t audio:f target:n actual:n",
      search="surah notes", filters="student session teacher date kind outcome", sync=True, title="surah", scope="student__account",
      stats={"passed": {"outcome": "PASSED"}, "revision": {"kind": "REVISION"}, "new_memorization": {"kind": "NEW"}}),
    M("HifzProgress", "student:fk!(m08.Student) current_juz:i current_surah:c80 completed_juz:n completion_pct:n revision_juz:n tajweed_pct:n updated_on:d", filters="student"),
    M("HifzReview", "record:fk!(m14.HifzRecord) reviewer:acct note:t result:c40"),
    M("KhatmahRecord", "student:fk!(m08.Student) kind:e(HIFZ|TILAWAH) start_date:d completion_date:d teacher:fk(m10.StaffRecord) certificate_no:c60 assessment:t"),
]}

MODULES["m15_attendance"] = {"models": [
    M("AttendanceSession", "kind:e(GENERAL|LESSON|EVENT|TEACHER|STAFF|TRANSPORT) school_class:fk(m11.SchoolClass) lesson:fk(m13.Lesson) event:fk(m31.Event) trip:fk(m27.Trip) date:d! period:c40 taken_by:acct state:e(OPEN|SUBMITTED|LOCKED)",
      filters="kind school_class lesson date state", sync=True, title="date",
      wf={"OPEN": ["SUBMITTED"], "SUBMITTED": ["LOCKED", "OPEN"], "LOCKED": []}, act={"submit": ("SUBMITTED", "update"), "lock": ("LOCKED", "approve")},
      stats={"open": {"state": "OPEN"}, "submitted": {"state": "SUBMITTED"}}, tabs={"records": ("m15.AttendanceRecord", "session")}, scope="taken_by"),
    M("AttendanceRecord", "session:fk(m15.AttendanceSession) student:fk(m08.Student) staff:fk(m10.StaffRecord) date:d! status_code:e(PRESENT|ABSENT|LATE|EXCUSED|MEDICAL|OFFICIAL_LEAVE|HALF_DAY|LEFT_EARLY|NOT_RECORDED) method:e(MANUAL|QR|ID|PIN|BIOMETRIC|DEVICE|VOICE) note:c200 marked_at:dt",
      filters="session student staff date status_code", sync=True, title="date", scope="student__account"),
    M("AttendanceAlert", "student:fk(m08.Student) kind:c40 detail:t state:e(OPEN|FOLLOWED_UP|RESOLVED)", filters="student state kind"),
]}

MODULES["m16_timetable"] = {"models": [
    M("TimetablePeriod", "name:c60! start:c8 end:c8 kind:e(LESSON|BREAK|LUNCH|ASSEMBLY|SALAH|MEETING|ACTIVITY|HIFZ|EXAM) order:i"),
    M("TimetableVersion", "name:c120! term:fk(m06.Term) kind:e(CLASS|EXAM|HIFZ|ACTIVITY) state:e(DRAFT|APPROVED|PUBLISHED|SUPERSEDED) version_no:i effective_from:d",
      wf={"DRAFT": ["APPROVED"], "APPROVED": ["PUBLISHED", "DRAFT"], "PUBLISHED": ["SUPERSEDED"], "SUPERSEDED": []},
      act={"approve": ("APPROVED", "approve"), "publish": ("PUBLISHED", "approve")}, tabs={"slots": ("m16.TimetableSlot", "version")}),
    M("TimetableSlot", "version:fk!(m16.TimetableVersion) weekday:i! period:fk(m16.TimetablePeriod) school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) teacher:fk(m10.StaffRecord) room:fk(m06.Room) note:c160",
      filters="version weekday school_class teacher room", scope="teacher__account"),
    M("Substitution", "slot:fk!(m16.TimetableSlot) date:d! substitute:fk(m10.StaffRecord) reason:t state:e(PROPOSED|CONFIRMED|CANCELLED)"),
    M("TimetableTemplate", "name:c120! data:j"),
]}

MODULES["m17_assignments"] = {"models": [
    M("Assignment", "title:c200! school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) lesson:fk(m13.Lesson) teacher:fk(m10.StaffRecord) due_at:dt instructions:t submission_types:l max_score:n late_policy:j state:e(DRAFT|PUBLISHED|CLOSED) assessment:fk(m18.Assessment)",
      search="title", filters="school_class subject teacher state", scope="teacher__account", sync=True,
      wf={"DRAFT": ["PUBLISHED"], "PUBLISHED": ["CLOSED"], "CLOSED": ["PUBLISHED"]}, act={"publish": ("PUBLISHED", "update"), "close": ("CLOSED", "update")},
      stats={"published": {"state": "PUBLISHED"}, "drafts": {"state": "DRAFT"}}, tabs={"submissions": ("m17.Submission", "assignment")}),
    M("AssignmentTarget", "assignment:fk!(m17.Assignment) student:fk!(m08.Student)"),
    M("Submission", "assignment:fk!(m17.Assignment) student:fk!(m08.Student) text:t file:f audio:f submitted_at:dt is_late:b state:e(NOT_SUBMITTED|SUBMITTED|MARKED|RETURNED|RESUBMIT) score:n? feedback:t plagiarism_hint:n?",
      filters="assignment student state", scope="student__account", sync=True,
      wf={"NOT_SUBMITTED": ["SUBMITTED"], "SUBMITTED": ["MARKED", "RESUBMIT"], "MARKED": ["RETURNED", "SUBMITTED"], "RETURNED": ["RESUBMIT"], "RESUBMIT": ["SUBMITTED"]},
      act={"mark": ("MARKED", "update"), "return": ("RETURNED", "update")}),
]}

MODULES["m18_assessment"] = {"models": [
    M("Assessment", "title:c200! school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) term:fk(m06.Term) component_key:c40 kind:e(TEST|QUIZ|ASSIGNMENT|CLASSWORK|PROJECT|PRACTICAL|CA|MIDTERM|EXAM) max_score:n! date:d state:e(DRAFT|OPEN|SCORES_ENTERED|CLOSED) source:e(MANUAL|LMS_QUIZ|ASSIGNMENT|IMPORT) teacher:fk(m10.StaffRecord)",
      search="title", filters="school_class subject term kind state", scope="teacher__account", sync=True,
      wf={"DRAFT": ["OPEN"], "OPEN": ["SCORES_ENTERED", "DRAFT"], "SCORES_ENTERED": ["CLOSED", "OPEN"], "CLOSED": []},
      act={"open": ("OPEN", "update"), "close": ("CLOSED", "approve")},
      stats={"open": {"state": "OPEN"}, "scores_entered": {"state": "SCORES_ENTERED"}}, tabs={"scores": ("m18.ScoreEntry", "assessment")}),
    M("ScoreEntry", "assessment:fk!(m18.Assessment) student:fk!(m08.Student) raw:n? score_status:e(OK|MISSING|ABSENT|EXEMPT|NOT_SUBMITTED) method:e(MANUAL|VOICE|EXCEL|OCR|IMPORT|LMS) note:c200 entered_by:acct",
      filters="assessment student score_status", sync=True, unique=[("assessment", "student")], scope="student__account", title="raw"),
    M("ExamSchedule", "name:c160! term:fk(m06.Term) start_date:d end_date:d state:e(DRAFT|PUBLISHED|CLOSED)",
      wf={"DRAFT": ["PUBLISHED"], "PUBLISHED": ["CLOSED"], "CLOSED": []}, act={"publish": ("PUBLISHED", "approve")}, tabs={"sittings": ("m18.ExamSitting", "schedule")}),
    M("ExamSitting", "schedule:fk!(m18.ExamSchedule) subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) date:d start:c8 end:c8 room:fk(m06.Room) invigilator:fk(m10.StaffRecord) assessment:fk(m18.Assessment)", filters="schedule date school_class"),
    M("ScoreImportJob", "assessment:fk(m18.Assessment) source:e(EXCEL|OCR|API|VOICE) rows:l issues:l state:e(PROPOSED|CONFIRMED|DISCARDED)",
      wf={"PROPOSED": ["CONFIRMED", "DISCARDED"], "CONFIRMED": [], "DISCARDED": []}),
]}

MODULES["m19_results"] = {"models": [
    M("ResultRule", "name:c120! version:c20 level:fk(m06.Level) subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) config:j is_active:b supersedes:fk(m19.ResultRule) grading_system:fk(m06.GradingSystem) notes:t",
      search="name", filters="level subject is_active", doc="Versioned result configuration (components, weights, grading, GPA, ranking)."),
    M("ReportComment", "student:fk!(m08.Student) term:fk(m06.Term) kind:e(SUBJECT|FORM_TEACHER|PRINCIPAL) subject:fk(m12.Subject) text:t ai_drafted:b state:e(DRAFT|APPROVED) author:acct",
      filters="student term kind state", wf={"DRAFT": ["APPROVED"], "APPROVED": ["DRAFT"]}, act={"approve": ("APPROVED", "update")}, scope="student__account"),
]}

MODULES["m20_reports"] = {"models": [
    M("ReportTemplate", "name:c120! kind:e(REPORT_CARD|TRANSCRIPT|CERTIFICATE|BROADSHEET|RESULT_SHEET|ID_CARD|LETTER|STATEMENT) layout:j branding:j is_default:b active:b", filters="kind is_default"),
    M("ReportCard", "number:c60 student:fk!(m08.Student) term:fk(m06.Term) school_class:fk(m11.SchoolClass) template:fk(m20.ReportTemplate) state:e(DRAFT|APPROVED|PUBLISHED|REVISED) version_no:i data:j pdf:f qr_token:c64 approved_by:acct",
      filters="student term school_class state", title="number", auto={"number": "report_card"}, scope="student__account",
      wf={"DRAFT": ["APPROVED"], "APPROVED": ["PUBLISHED", "DRAFT"], "PUBLISHED": ["REVISED"], "REVISED": ["APPROVED"]},
      act={"approve": ("APPROVED", "approve"), "publish": ("PUBLISHED", "approve")}),
    M("Transcript", "number:c60 student:fk!(m08.Student) data:j state:e(DRAFT|ISSUED|REVOKED) pdf:f qr_token:c64 issued_on:d signed_by:acct", title="number", auto={"number": "transcript"}, scope="student__account",
      wf={"DRAFT": ["ISSUED"], "ISSUED": ["REVOKED"], "REVOKED": []}, act={"issue": ("ISSUED", "approve"), "revoke": ("REVOKED", "approve")}),
    M("Certificate", "number:c60 student:fk(m08.Student) kind:c60! title:c160 issued_on:d data:j state:e(ISSUED|REVOKED) pdf:f qr_token:c64 staff:fk(m10.StaffRecord)", title="number", auto={"number": "certificate"},
      wf={"ISSUED": ["REVOKED"], "REVOKED": []}, act={"revoke": ("REVOKED", "approve")}, filters="kind student state"),
    M("BulkDocumentJob", "kind:c40 params:j state:e(QUEUED|RUNNING|DONE|FAILED) total:i done:i file:f"),
]}

MODULES["m21_fees"] = {"models": [
    M("FeeType", "name:c120! category:c40 taxable:b"),
    M("FeeStructure", "name:c160! school_class:fk(m11.SchoolClass) level:fk(m06.Level) session:fk(m06.AcademicSession) term:fk(m06.Term) active:b", filters="school_class session term", tabs={"items": ("m21.FeeStructureItem", "structure")}),
    M("FeeStructureItem", "structure:fk!(m21.FeeStructure) fee_type:fk(m21.FeeType) description:c160 amount:m!"),
    M("Discount", "name:c120! kind:e(PERCENT|FIXED|SIBLING|SCHOLARSHIP|WAIVER) value:n active:b requires_approval:b"),
    M("StudentDiscount", "student:fk!(m08.Student) discount:fk(m21.Discount) term:fk(m06.Term) state:e(PENDING|APPROVED|REJECTED) note:t",
      wf={"PENDING": ["APPROVED", "REJECTED"], "APPROVED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
    M("Invoice", "number:c60 student:fk!(m08.Student) session:fk(m06.AcademicSession) term:fk(m06.Term) total_kobo:m paid_kobo:m discount_kobo:m currency:c3 state:e(DRAFT|ISSUED|PARTIAL|PAID|OVERDUE|CANCELLED|WRITTEN_OFF) due_date:d issued_on:d",
      filters="student term state", title="number", auto={"number": "invoice"}, scope="student__account", search="number",
      wf={"DRAFT": ["ISSUED", "CANCELLED"], "ISSUED": ["PARTIAL", "PAID", "OVERDUE", "CANCELLED", "WRITTEN_OFF"], "PARTIAL": ["PAID", "OVERDUE", "WRITTEN_OFF"], "OVERDUE": ["PARTIAL", "PAID", "WRITTEN_OFF"], "PAID": [], "CANCELLED": [], "WRITTEN_OFF": []},
      act={"issue": ("ISSUED", "approve"), "cancel": ("CANCELLED", "approve")},
      stats={"overdue": {"state": "OVERDUE"}, "paid": {"state": "PAID"}, "partial": {"state": "PARTIAL"}}, sens={},
      tabs={"lines": ("m21.InvoiceLine", "invoice"), "payments": ("m21.Payment", "invoice"), "instalments": ("m21.Instalment", "invoice")}),
    M("InvoiceLine", "invoice:fk!(m21.Invoice) fee_type:fk(m21.FeeType) description:c200 amount_kobo:m"),
    M("Instalment", "invoice:fk!(m21.Invoice) due_date:d amount_kobo:m paid_kobo:m state:e(PENDING|PARTIAL|PAID|OVERDUE)"),
    M("Payment", "number:c60 invoice:fk(m21.Invoice) student:fk(m08.Student) amount_kobo:m! method:e(CASH|BANK|TRANSFER|ONLINE|POS) reference:c120 gateway:c30 state:e(PENDING|VERIFIED|FAILED|REVERSED) paid_at:dt verified_by:acct payer_account:acct raw:j",
      filters="invoice student state method", title="number", auto={"number": "payment"}, scope="payer_account", search="number reference",
      wf={"PENDING": ["VERIFIED", "FAILED"], "VERIFIED": ["REVERSED"], "FAILED": [], "REVERSED": []}, act={"verify": ("VERIFIED", "approve"), "reverse": ("REVERSED", "approve")},
      stats={"pending": {"state": "PENDING"}, "verified": {"state": "VERIFIED"}}),
    M("Receipt", "number:c60 payment:fk!(m21.Payment) student:fk(m08.Student) amount_kobo:m issued_on:d pdf:f qr_token:c64", title="number", auto={"number": "receipt"}),
    M("Refund", "payment:fk!(m21.Payment) amount_kobo:m! reason:t state:e(REQUESTED|APPROVED|REJECTED|PAID) approved_by:acct",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["PAID"], "REJECTED": [], "PAID": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "pay": ("PAID", "approve")}),
    M("WriteOff", "invoice:fk!(m21.Invoice) amount_kobo:m! reason:t state:e(REQUESTED|APPROVED|REJECTED)",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
    M("PaymentDispute", "student:fk(m08.Student) payment:fk(m21.Payment) amount_kobo:m reference:c120 evidence:f description:t state:e(OPEN|INVESTIGATING|RESOLVED|REJECTED) resolution:t",
      wf={"OPEN": ["INVESTIGATING", "REJECTED"], "INVESTIGATING": ["RESOLVED", "REJECTED"], "RESOLVED": [], "REJECTED": []}, act={"resolve": ("RESOLVED", "approve")}),
    M("LedgerAccount", "code:c20! name:c120! kind:e(ASSET|LIABILITY|INCOME|EXPENSE|EQUITY) module:c30", unique=[("school", "code")], doc="Chart of accounts. Fees, Sales, PTA income kept in separate accounts."),
    M("JournalEntry", "date:d! memo:c200 source:c40 source_id:c40 balanced:b", filters="source date", tabs={"lines": ("m21.JournalLine", "entry")}),
    M("JournalLine", "entry:fk!(m21.JournalEntry) account:fk!(m21.LedgerAccount) debit_kobo:m credit_kobo:m"),
]}

MODULES["m22_sales"] = {"models": [
    M("Customer", "name:c160! phone:c25 kind:e(STUDENT|PARENT|STAFF|EXTERNAL) student:fk(m08.Student) account:acct", search="name phone"),
    M("Sale", "number:c60 customer:fk(m22.Customer) student:fk(m08.Student) customer_name:c160 kind:e(STUDENT|PARENT|STAFF|EXTERNAL) total_kobo:m discount_kobo:m paid_kobo:m method:e(CASH|TRANSFER|POS|ONLINE|ACCOUNT) state:e(OPEN|COMPLETED|RETURNED|VOID) store:fk(m23.Store) cashier:acct completed_at:dt",
      filters="state kind store cashier", title="number", auto={"number": "sale"}, search="number customer_name", scope="cashier",
      wf={"OPEN": ["COMPLETED", "VOID"], "COMPLETED": ["RETURNED"], "RETURNED": [], "VOID": []}, act={"void": ("VOID", "approve")},
      stats={"completed": {"state": "COMPLETED"}, "open": {"state": "OPEN"}}, tabs={"lines": ("m22.SaleLine", "sale")}),
    M("SaleLine", "sale:fk!(m22.Sale) product:fk!(m23.Product) quantity:n! unit_price_kobo:m discount_kobo:m"),
    M("SaleReturn", "sale:fk!(m22.Sale) reason:t amount_kobo:m state:e(REQUESTED|APPROVED|REJECTED|REFUNDED) lines:l",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["REFUNDED"], "REJECTED": [], "REFUNDED": []}, act={"approve": ("APPROVED", "approve"), "refund": ("REFUNDED", "approve")}),
    M("CashUp", "date:d! cashier:acct expected_kobo:m counted_kobo:m variance_kobo:m state:e(OPEN|SUBMITTED|APPROVED) note:t",
      wf={"OPEN": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "OPEN"], "APPROVED": []}, act={"submit": ("SUBMITTED", "update"), "approve": ("APPROVED", "approve")}),
]}

MODULES["m23_inventory"] = {"models": [
    M("Store", "name:c120! campus:fk(m06.Campus) keeper:acct is_sales_point:b"),
    M("ProductCategory", "name:c120! parent:fk(m23.ProductCategory)"),
    M("Product", "sku:c60 name:c160! category:fk(m23.ProductCategory) unit:c20 price_kobo:m cost_kobo:m reorder_level:n barcode:c80 qr_token:c64 photo:f sellable:b",
      search="name sku barcode", filters="category sellable", stats={"sellable": {"sellable": True}}, tabs={"stock": ("m23.StockLevel", "product"), "movements": ("m23.StockMovement", "product")}),
    M("StockLevel", "store:fk!(m23.Store) product:fk!(m23.Product) quantity:n", unique=[("store", "product")], filters="store product"),
    M("StockMovement", "store:fk!(m23.Store) product:fk!(m23.Product) kind:e(RECEIVE|ISSUE|SOLD|ADJUST|TRANSFER_IN|TRANSFER_OUT|RETURN) quantity:n! reference:c80 note:c200 actor:acct", filters="store product kind"),
    M("StockTransfer", "from_store:fk!(m23.Store) to_store:fk!(m23.Store) state:e(REQUESTED|APPROVED|IN_TRANSIT|RECEIVED|REJECTED) lines:l",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["IN_TRANSIT"], "IN_TRANSIT": ["RECEIVED"], "RECEIVED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "ship": ("IN_TRANSIT", "update"), "receive": ("RECEIVED", "update")}),
    M("StockCount", "store:fk!(m23.Store) date:d state:e(OPEN|SUBMITTED|APPROVED) note:t", wf={"OPEN": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "OPEN"], "APPROVED": []}, act={"approve": ("APPROVED", "approve")}, tabs={"lines": ("m23.StockCountLine", "count")}),
    M("StockCountLine", "count:fk!(m23.StockCount) product:fk!(m23.Product) expected:n counted:n variance:n"),
    M("Supplier", "name:c160! phone:c25 email:c120 address:t", search="name"),
    M("PurchaseRequest", "number:c60 supplier:fk(m23.Supplier) store:fk(m23.Store) state:e(DRAFT|SUBMITTED|APPROVED|ORDERED|RECEIVED|REJECTED) total_kobo:m lines:l requested_by:acct", title="number", auto={"number": "purchase"},
      wf={"DRAFT": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "REJECTED"], "APPROVED": ["ORDERED"], "ORDERED": ["RECEIVED"], "RECEIVED": [], "REJECTED": ["DRAFT"]},
      act={"submit": ("SUBMITTED", "update"), "approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "order": ("ORDERED", "approve"), "receive": ("RECEIVED", "update")}),
]}

MODULES["m24_payroll"] = {"models": [
    M("SalaryStructure", "name:c120! earnings:l deductions:l"),
    M("StaffSalary", "staff:fk!(m10.StaffRecord) structure:fk(m24.SalaryStructure) basic_kobo:m allowances:l deductions:l bank_name:c80 account_no:x effective_from:d",
      sens={"basic_kobo": "payroll.salary.view", "allowances": "payroll.salary.view", "deductions": "payroll.salary.view", "account_no": "payroll.salary.view", "bank_name": "payroll.salary.view"}, filters="staff"),
    M("PayRun", "period:c40! state:e(DRAFT|CALCULATING|UNDER_REVIEW|APPROVED|PROCESSED|PAID|LOCKED) gross_kobo:m deductions_kobo:m net_kobo:m staff_count:i frequency:c20",
      title="period", filters="state period", sens={"gross_kobo": "payroll.salary.view", "net_kobo": "payroll.salary.view", "deductions_kobo": "payroll.salary.view"},
      wf={"DRAFT": ["CALCULATING"], "CALCULATING": ["UNDER_REVIEW", "DRAFT"], "UNDER_REVIEW": ["APPROVED", "DRAFT"], "APPROVED": ["PROCESSED", "UNDER_REVIEW"], "PROCESSED": ["PAID"], "PAID": ["LOCKED"], "LOCKED": []},
      act={"review": ("UNDER_REVIEW", "update"), "approve": ("APPROVED", "approve"), "process": ("PROCESSED", "approve"), "mark_paid": ("PAID", "approve"), "lock": ("LOCKED", "approve")},
      tabs={"lines": ("m24.PayRunLine", "run")}, stats={"paid": {"state": "PAID"}, "pending": {"state": "UNDER_REVIEW"}}),
    M("PayRunLine", "run:fk!(m24.PayRun) staff:fk!(m10.StaffRecord) gross_kobo:m deductions_kobo:m net_kobo:m previous_net_kobo:m variance:j flags:l state:e(READY|REVIEW|PAID|FAILED)",
      sens={"gross_kobo": "payroll.salary.view", "net_kobo": "payroll.salary.view", "deductions_kobo": "payroll.salary.view", "previous_net_kobo": "payroll.salary.view"}),
    M("Payslip", "number:c60 line:fk!(m24.PayRunLine) staff:fk(m10.StaffRecord) pdf:f qr_token:c64", title="number", auto={"number": "payslip"}, scope="staff__account"),
    M("SalaryAdvance", "staff:fk!(m10.StaffRecord) amount_kobo:m! months:i balance_kobo:m state:e(REQUESTED|APPROVED|REPAYING|CLEARED|REJECTED)",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["REPAYING"], "REPAYING": ["CLEARED"], "CLEARED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
    M("PayrollAdjustment", "run:fk(m24.PayRun) staff:fk(m10.StaffRecord) kind:c40 amount_kobo:m reason:t state:e(REQUESTED|APPROVED|REJECTED)",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
    M("OvertimeRecord", "staff:fk!(m10.StaffRecord) date:d hours:n rate_kobo:m kind:c40 state:e(PENDING|APPROVED|REJECTED)"),
]}

MODULES["m25_communication"] = {"models": [
    M("Announcement", "title:c200! body:t! audience:j priority:e(NORMAL|IMPORTANT|URGENT) channels:l publish_at:dt expires_at:dt requires_ack:b state:e(DRAFT|SCHEDULED|SENT|EXPIRED) sender:acct attachments:l recipients_count:i",
      search="title body", filters="state priority", wf={"DRAFT": ["SCHEDULED", "SENT"], "SCHEDULED": ["SENT", "DRAFT"], "SENT": ["EXPIRED"], "EXPIRED": []},
      act={"send": ("SENT", "approve"), "schedule": ("SCHEDULED", "update")}, stats={"sent": {"state": "SENT"}, "scheduled": {"state": "SCHEDULED"}, "drafts": {"state": "DRAFT"}}),
    M("AnnouncementReceipt", "announcement:fk!(m25.Announcement) account:acct delivered_at:dt read_at:dt acknowledged_at:dt", filters="announcement account"),
    M("MessageThread", "subject:c200! kind:e(DIRECT|COMPLAINT|FEEDBACK|REQUEST) student:fk(m08.Student) started_by:acct participants:l state:e(OPEN|CLOSED|ARCHIVED_THREAD) escalation_level:i", search="subject", tabs={"messages": ("m25.Message", "thread")}),
    M("Message", "thread:fk!(m25.MessageThread) sender:acct body:t! internal:b attachments:l read_by:l", scope="sender"),
    M("RequestCategory", "name:c120! form_schema:j department:fk(m06.Department) sla_hours:i default_assignee:acct active:b"),
    M("Request", "number:c60 category:fk(m25.RequestCategory) student:fk(m08.Student) requester:acct subject:c200 form_data:j state:e(SUBMITTED|RECEIVED|UNDER_REVIEW|NEEDS_INFORMATION|APPROVED|REJECTED|COMPLETED) assigned_to:acct department:fk(m06.Department) sla_due:dt priority:e(NORMAL|HIGH|URGENT) is_complaint:b anonymous:b satisfaction:c20 satisfaction_comment:t escalation_level:i attachments:l",
      title="number", auto={"number": "request"}, search="number subject", filters="category state assigned_to priority is_complaint", scope="requester",
      wf={"SUBMITTED": ["RECEIVED"], "RECEIVED": ["UNDER_REVIEW"], "UNDER_REVIEW": ["NEEDS_INFORMATION", "APPROVED", "REJECTED", "COMPLETED"], "NEEDS_INFORMATION": ["UNDER_REVIEW"], "APPROVED": ["COMPLETED"], "REJECTED": [], "COMPLETED": []},
      act={"receive": ("RECEIVED", "update"), "review": ("UNDER_REVIEW", "update"), "need_info": ("NEEDS_INFORMATION", "update"), "approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "complete": ("COMPLETED", "update")},
      stats={"open": {"state__in": ["SUBMITTED", "RECEIVED", "UNDER_REVIEW", "NEEDS_INFORMATION"]}, "completed": {"state": "COMPLETED"}, "complaints": {"is_complaint": True}},
      tabs={"notes": ("m25.RequestNote", "request")}),
    M("RequestNote", "request:fk!(m25.Request) author:acct body:t! internal:b", doc="Internal notes are invisible to parents."),
    M("AvailabilitySlot", "staff:fk(m10.StaffRecord) start_at:dt! end_at:dt! mode:e(PHYSICAL|PHONE|VIDEO) booked:b"),
    M("Appointment", "requester:acct staff:fk(m10.StaffRecord) student:fk(m08.Student) slot:fk(m25.AvailabilitySlot) start_at:dt mode:e(PHYSICAL|PHONE|VIDEO) state:e(REQUESTED|APPROVED|REJECTED|COMPLETED|CANCELLED) purpose:t", scope="requester",
      wf={"REQUESTED": ["APPROVED", "REJECTED", "CANCELLED"], "APPROVED": ["COMPLETED", "CANCELLED"], "REJECTED": [], "COMPLETED": [], "CANCELLED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "complete": ("COMPLETED", "update")}),
    M("EmergencyAlert", "title:c200! message:t! audience:j state:e(DRAFT|SENT) sent_at:dt sent_by:acct recipients_count:i", wf={"DRAFT": ["SENT"], "SENT": []}, act={"send": ("SENT", "approve")}),
    M("EmergencyAck", "alert:fk!(m25.EmergencyAlert) account:acct acknowledged_at:dt", unique=[("alert", "account")]),
    M("CommunicationTemplate", "kind:c60! lang:c5 title:c200 body:t"),
]}

MODULES["m26_documents"] = {"models": [
    M("DocumentType", "name:c120! category:e(STUDENT|STAFF|SCHOOL|ACADEMIC) requires_verification:b expiry_alert_days:l retention_days:i"),
    M("Document", "number:c60 doc_type:fk(m26.DocumentType) owner_kind:e(STUDENT|STAFF|SCHOOL|FAMILY) student:fk(m08.Student) staff:fk(m10.StaffRecord) title:c200! file:f state:e(PENDING|VERIFIED|REJECTED|EXPIRED|NEEDS_UPDATE|ARCHIVED_DOC) expires_on:d version_no:i supersedes:fk(m26.Document) verified_by:acct verified_at:dt verification_note:t ocr:j visibility:l qr_token:c64 legal_hold:b sensitivity:e(NORMAL|RESTRICTED)",
      title="title", auto={"number": "document"}, search="number title", filters="doc_type owner_kind student staff state sensitivity", scope="student__account",
      wf={"PENDING": ["VERIFIED", "REJECTED", "NEEDS_UPDATE"], "VERIFIED": ["EXPIRED", "NEEDS_UPDATE", "ARCHIVED_DOC"], "REJECTED": ["PENDING"], "EXPIRED": ["PENDING", "ARCHIVED_DOC"], "NEEDS_UPDATE": ["PENDING"], "ARCHIVED_DOC": []},
      act={"verify": ("VERIFIED", "approve"), "reject": ("REJECTED", "approve"), "archive": ("ARCHIVED_DOC", "update")},
      stats={"pending_verification": {"state": "PENDING"}, "verified": {"state": "VERIFIED"}, "expired": {"state": "EXPIRED"}}, tabs={"versions": ("m26.Document", "supersedes"), "shares": ("m26.DocumentShare", "document")}),
    M("DocumentShare", "document:fk!(m26.Document) kind:e(INTERNAL|PARENT_PORTAL|STUDENT_PORTAL|SECURE_LINK) token_hash:c64 expires_at:dt shared_with:acct revoked:b"),
    M("DigitalForm", "name:c160! schema:j state:e(DRAFT|PUBLISHED|CLOSED) requires_signature:b",
      wf={"DRAFT": ["PUBLISHED"], "PUBLISHED": ["CLOSED"], "CLOSED": ["PUBLISHED"]}, act={"publish": ("PUBLISHED", "update")}),
    M("FormSubmission", "form:fk!(m26.DigitalForm) submitter:acct student:fk(m08.Student) data:j signature:fk(m26.Signature) state:e(SUBMITTED|REVIEWED|APPROVED|REJECTED)", scope="submitter"),
    M("Signature", "signer:acct signed_at:dt ip:c45 content_hash:c64 purpose:c80", doc="Auditable signature events."),
    M("RetentionRule", "doc_type:fk(m26.DocumentType) days:i action:e(ARCHIVE|DELETE) legal_hold_exempt:b"),
]}

MODULES["m27_transport"] = {"models": [
    M("Vehicle", "number:c40! plate:c30 vehicle_type:c40 capacity:i state:e(ACTIVE|MAINTENANCE|RETIRED) insurance_expiry:d registration_expiry:d inspection_expiry:d asset:fk(m30.Asset) route:fk(m27.Route)",
      search="number plate", filters="state route", stats={"active": {"state": "ACTIVE"}, "maintenance": {"state": "MAINTENANCE"}},
      tabs={"trips": ("m27.Trip", "vehicle"), "fuel": ("m27.FuelLog", "vehicle"), "students": ("m27.StudentTransport", "route")}),
    M("Driver", "full_name:c160! staff:fk(m10.StaffRecord) phone:c25 license_no:c60 license_expiry:d state:e(ACTIVE|OFF_DUTY|SUSPENDED) is_assistant:b", search="full_name"),
    M("Route", "name:c120! description:t fee_kobo:m active:b", tabs={"stops": ("m27.RouteStop", "route"), "students": ("m27.StudentTransport", "route")}),
    M("RouteStop", "route:fk!(m27.Route) name:c120! latitude:n? longitude:n? pickup_time:c8 dropoff_time:c8 order:i"),
    M("StudentTransport", "student:fk!(m08.Student) route:fk!(m27.Route) stop:fk(m27.RouteStop) active:b", filters="student route", scope="student__account", unique=[("student", "route")]),
    M("Trip", "number:c60 route:fk(m27.Route) vehicle:fk(m27.Vehicle) driver:fk(m27.Driver) date:d! direction:e(MORNING|AFTERNOON) state:e(SCHEDULED|STARTED|IN_TRANSIT|COMPLETED|DELAYED|CANCELLED) delay_minutes:i", title="number", auto={"number": "trip"},
      filters="route vehicle date state direction", wf={"SCHEDULED": ["STARTED", "CANCELLED"], "STARTED": ["IN_TRANSIT", "DELAYED", "CANCELLED"], "IN_TRANSIT": ["COMPLETED", "DELAYED"], "DELAYED": ["IN_TRANSIT", "COMPLETED", "CANCELLED"], "COMPLETED": [], "CANCELLED": []},
      act={"start": ("STARTED", "update"), "complete": ("COMPLETED", "update"), "delay": ("DELAYED", "update")}, stats={"in_transit": {"state": "IN_TRANSIT"}, "delayed": {"state": "DELAYED"}, "completed": {"state": "COMPLETED"}}, tabs={"logs": ("m27.TripLog", "trip")}, sync=True),
    M("TripLog", "trip:fk!(m27.Trip) student:fk(m08.Student) event:e(PICKED_UP|ARRIVED|DROPPED_OFF|NOT_PICKED|WRONG_BUS|WRONG_STOP|UNAUTHORIZED_PICKUP) stop:fk(m27.RouteStop) method:e(QR|ID|MANUAL) at:dt", filters="trip student event", sync=True, scope="student__account"),
    M("AuthorizedPickup", "student:fk!(m08.Student) name:c160! relationship:c60 phone:c25 pin_hash:c128 qr_token:c64 active:b", scope="student__account"),
    M("FuelLog", "vehicle:fk!(m27.Vehicle) date:d liters:n price_kobo:m odometer:i supplier:c120"),
    M("VehicleLocation", "vehicle:fk!(m27.Vehicle) latitude:n! longitude:n! at:dt", doc="Only used when the live_tracking feature flag is on."),
]}

MODULES["m28_health"] = {"models": [
    M("HealthProfile", "student:fk!(m08.Student) blood_group:c8 allergies:x conditions:x medications:x emergency_contact:x notes:x",
      sens={k: "health.record.view" for k in ("blood_group", "allergies", "conditions", "medications", "emergency_contact", "notes")}, unique=[("student",)], sread=True, scope="student__account", filters="student"),
    M("ClinicVisit", "student:fk!(m08.Student) visited_at:dt complaint:x treatment:x nurse:acct parent_notified:b referral:x",
      sens={k: "health.record.view" for k in ("complaint", "treatment", "referral")}, sread=True, filters="student parent_notified", scope="student__account"),
    M("HealthScreening", "student:fk!(m08.Student) kind:c60 result:x date:d", sens={"result": "health.record.view"}, sread=True),
    M("MedicalConsent", "student:fk!(m08.Student) kind:c80 given_by:acct given_at:dt state:e(REQUESTED|GIVEN|DECLINED|WITHDRAWN)",
      wf={"REQUESTED": ["GIVEN", "DECLINED"], "GIVEN": ["WITHDRAWN"], "DECLINED": ["GIVEN"], "WITHDRAWN": ["GIVEN"]}),
    M("HealthIncident", "student:fk!(m08.Student) severity:e(MINOR|MODERATE|SERIOUS|EMERGENCY) description:x state:e(REPORTED|ATTENDED|PARENT_NOTIFIED|CLOSED) reported_by:acct occurred_at:dt",
      sens={"description": "health.record.view"}, sread=True, wf={"REPORTED": ["ATTENDED"], "ATTENDED": ["PARENT_NOTIFIED", "CLOSED"], "PARENT_NOTIFIED": ["CLOSED"], "CLOSED": []},
      act={"attend": ("ATTENDED", "update"), "notify_parent": ("PARENT_NOTIFIED", "update"), "close": ("CLOSED", "update")}, stats={"open": {"state__in": ["REPORTED", "ATTENDED"]}}),
    M("MedicalDocument", "student:fk!(m08.Student) title:c160 file:f", sread=True),
]}

MODULES["m29_library"] = {"models": [
    M("BookCategory", "name:c120!"),
    M("Book", "title:c200! author:c160 isbn:c30 category:fk(m29.BookCategory) publisher:c160 language:c40 is_digital:b file:f description:t cover:f",
      search="title author isbn", filters="category language is_digital", tabs={"copies": ("m29.BookCopy", "book")}, stats={"digital": {"is_digital": True}}),
    M("BookCopy", "book:fk!(m29.Book) barcode:c80 state:e(AVAILABLE|ISSUED|RESERVED|LOST|DAMAGED) shelf:c60", search="barcode", filters="book state", stats={"available": {"state": "AVAILABLE"}, "issued": {"state": "ISSUED"}}),
    M("LibraryMember", "number:c60 kind:e(STUDENT|STAFF) student:fk(m08.Student) staff:fk(m10.StaffRecord) state:e(ACTIVE|BLOCKED)", title="number", auto={"number": "library_member"}, tabs={"loans": ("m29.Loan", "member")}),
    M("Loan", "copy:fk!(m29.BookCopy) member:fk!(m29.LibraryMember) issued_on:d due_on:d returned_on:d renewals:i state:e(ISSUED|RETURNED|OVERDUE|LOST)", filters="member copy state",
      wf={"ISSUED": ["RETURNED", "OVERDUE", "LOST"], "OVERDUE": ["RETURNED", "LOST"], "RETURNED": [], "LOST": []}, stats={"overdue": {"state": "OVERDUE"}, "issued": {"state": "ISSUED"}}),
    M("Reservation", "book:fk!(m29.Book) member:fk!(m29.LibraryMember) state:e(WAITING|READY|FULFILLED|CANCELLED)", wf={"WAITING": ["READY", "CANCELLED"], "READY": ["FULFILLED", "CANCELLED"], "FULFILLED": [], "CANCELLED": []}),
    M("Fine", "loan:fk(m29.Loan) member:fk(m29.LibraryMember) amount_kobo:m reason:c160 state:e(UNPAID|PAID|WAIVED)", wf={"UNPAID": ["PAID", "WAIVED"], "PAID": [], "WAIVED": []}, act={"waive": ("WAIVED", "approve")}),
]}

MODULES["m30_assets"] = {"models": [
    M("AssetCategory", "name:c120! depreciation_rate:n"),
    M("Asset", "code:c60 name:c160! category:fk(m30.AssetCategory) serial_no:c80 location:c160 custodian:acct condition:e(NEW|GOOD|FAIR|POOR|DAMAGED) value_kobo:m purchase_date:d warranty_expiry:d qr_token:c64 state:e(ACTIVE|IN_REPAIR|DISPOSED|LOST|TRANSFER_PENDING) photo:f",
      title="code", auto={"code": "asset"}, search="code name serial_no", filters="category condition state", stats={"active": {"state": "ACTIVE"}, "in_repair": {"state": "IN_REPAIR"}, "disposed": {"state": "DISPOSED"}},
      tabs={"maintenance": ("m30.MaintenanceRequest", "asset"), "transfers": ("m30.AssetTransfer", "asset"), "assignments": ("m30.AssetAssignment", "asset"), "verifications": ("m30.AssetVerification", "asset"), "schedules": ("m30.MaintenanceSchedule", "asset")}),
    M("AssetAssignment", "asset:fk!(m30.Asset) assignee:acct from_date:d to_date:d note:c200"),
    M("AssetTransfer", "asset:fk!(m30.Asset) from_location:c160 to_location:c160 to_custodian:acct state:e(REQUESTED|APPROVED|REJECTED|COMPLETED)",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["COMPLETED"], "REJECTED": [], "COMPLETED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "complete": ("COMPLETED", "update")}),
    M("MaintenanceSchedule", "asset:fk!(m30.Asset) task:c200 interval_days:i next_due:d active:b", filters="asset active"),
    M("MaintenanceRequest", "number:c60 asset:fk(m30.Asset) vehicle:fk(m27.Vehicle) issue:t priority:e(NORMAL|HIGH|URGENT) state:e(REPORTED|APPROVED|IN_PROGRESS|COMPLETED|REJECTED) cost_kobo:m vendor:c160 reported_by:acct due_date:d",
      title="number", auto={"number": "asset"}, filters="asset state priority", stats={"open": {"state__in": ["REPORTED", "APPROVED", "IN_PROGRESS"]}},
      wf={"REPORTED": ["APPROVED", "REJECTED"], "APPROVED": ["IN_PROGRESS"], "IN_PROGRESS": ["COMPLETED"], "COMPLETED": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "start": ("IN_PROGRESS", "update"), "complete": ("COMPLETED", "update"), "reject": ("REJECTED", "approve")}),
    M("AssetDisposal", "asset:fk!(m30.Asset) reason:t method:c80 state:e(REQUESTED|APPROVED|REJECTED|DISPOSED)", wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["DISPOSED"], "REJECTED": [], "DISPOSED": []}, act={"approve": ("APPROVED", "approve"), "dispose": ("DISPOSED", "approve")}),
    M("AssetVerification", "asset:fk!(m30.Asset) verified_by:acct condition:c40 note:t at:dt"),
]}

MODULES["m31_events"] = {"models": [
    M("Event", "number:c60 title:c200! kind:e(EVENT|SPORTS|COMPETITION|PTA|SEMINAR|EXCURSION|GRADUATION|ISLAMIC_PROGRAM|OTHER) start_at:dt! end_at:dt venue:c160 room:fk(m06.Room) audience:j capacity:i fee_kobo:m state:e(DRAFT|PENDING_APPROVAL|APPROVED|OPEN|ONGOING|COMPLETED|CANCELLED) organizer:acct budget_kobo:m requires_consent:b is_pta:b description:t",
      title="title", auto={"number": "event"}, search="title venue", filters="kind state is_pta", scope="organizer",
      wf={"DRAFT": ["PENDING_APPROVAL", "CANCELLED"], "PENDING_APPROVAL": ["APPROVED", "DRAFT"], "APPROVED": ["OPEN", "CANCELLED"], "OPEN": ["ONGOING", "CANCELLED"], "ONGOING": ["COMPLETED"], "COMPLETED": [], "CANCELLED": []},
      act={"submit": ("PENDING_APPROVAL", "update"), "approve": ("APPROVED", "approve"), "open": ("OPEN", "update"), "start": ("ONGOING", "update"), "complete": ("COMPLETED", "update"), "cancel": ("CANCELLED", "approve")},
      stats={"upcoming": {"state__in": ["APPROVED", "OPEN"]}, "pending_approval": {"state": "PENDING_APPROVAL"}, "completed": {"state": "COMPLETED"}},
      tabs={"registrations": ("m31.EventRegistration", "event"), "tasks": ("m31.EventTask", "event"), "budget": ("m31.EventBudgetLine", "event"), "feedback": ("m31.EventFeedback", "event"), "bookings": ("m31.EventResourceBooking", "event"), "media": ("m31.EventMedia", "event")}),
    M("EventRegistration", "event:fk!(m31.Event) student:fk(m08.Student) account:acct state:e(REGISTERED|WAITLIST|CANCELLED|ATTENDED) paid:b checkin_at:dt qr_token:c64 consent_given:b", filters="event student state", scope="account", sync=True),
    M("EventResourceBooking", "event:fk!(m31.Event) resource:c120 room:fk(m06.Room) start_at:dt end_at:dt"),
    M("EventTask", "event:fk!(m31.Event) title:c200! assignee:acct state:e(OPEN|DONE|CANCELLED) due_date:d"),
    M("EventBudgetLine", "event:fk!(m31.Event) item:c160 kind:e(EXPENSE|REVENUE) amount_kobo:m"),
    M("EventFeedback", "event:fk!(m31.Event) account:acct rating:i comment:t anonymous:b"),
    M("EventMedia", "event:fk!(m31.Event) title:c160 file:f"),
]}

MODULES["m32_discipline"] = {"models": [
    M("SeverityLevel", "name:c60! rank:i color:c20"),
    M("Case", "number:c60 student:fk!(m08.Student) kind:e(DISCIPLINE|WELFARE|SAFEGUARDING) severity:fk(m32.SeverityLevel) state:e(REPORTED|RECEIVED|UNDER_REVIEW|FACTS_RECORDED|ACTION|SUPPORT_PLAN|FOLLOW_UP|RESOLVED|CLOSED) reporter:acct summary:x facts:x restricted:b safeguarding:b assigned_to:acct occurred_at:dt",
      title="number", auto={"number": "case"}, search="number", filters="student kind state severity assigned_to", scope="reporter", sread=True,
      sens={"summary": "discipline.case.view", "facts": "discipline.case.view"},
      wf={"REPORTED": ["RECEIVED"], "RECEIVED": ["UNDER_REVIEW"], "UNDER_REVIEW": ["FACTS_RECORDED"], "FACTS_RECORDED": ["ACTION", "SUPPORT_PLAN", "RESOLVED"], "ACTION": ["FOLLOW_UP", "RESOLVED"], "SUPPORT_PLAN": ["FOLLOW_UP", "RESOLVED"], "FOLLOW_UP": ["RESOLVED"], "RESOLVED": ["CLOSED", "FOLLOW_UP"], "CLOSED": []},
      act={"receive": ("RECEIVED", "update"), "review": ("UNDER_REVIEW", "update"), "record_facts": ("FACTS_RECORDED", "update"), "action": ("ACTION", "approve"), "support_plan": ("SUPPORT_PLAN", "update"), "follow_up": ("FOLLOW_UP", "update"), "resolve": ("RESOLVED", "approve"), "close": ("CLOSED", "approve")},
      stats={"open": {"state__in": ["REPORTED", "RECEIVED", "UNDER_REVIEW", "FACTS_RECORDED", "ACTION", "SUPPORT_PLAN", "FOLLOW_UP"]}, "safeguarding": {"safeguarding": True}, "resolved": {"state": "RESOLVED"}},
      tabs={"notes": ("m32.CaseNote", "case"), "actions": ("m32.CaseAction", "case"), "support_plans": ("m32.SupportPlan", "case"), "follow_ups": ("m32.FollowUp", "case"), "evidence": ("m32.CaseEvidence", "case"), "appeals": ("m32.Appeal", "case")}),
    M("CaseNote", "case:fk!(m32.Case) body:x author:acct", sens={"body": "discipline.case.view"}, sread=True),
    M("CaseAction", "case:fk!(m32.Case) kind:c60 description:x state:e(PROPOSED|APPROVED|DONE|CANCELLED) approved_by:acct", sens={"description": "discipline.case.view"}, sread=True,
      wf={"PROPOSED": ["APPROVED", "CANCELLED"], "APPROVED": ["DONE", "CANCELLED"], "DONE": [], "CANCELLED": []}, act={"approve": ("APPROVED", "approve"), "done": ("DONE", "update")}),
    M("SupportPlan", "case:fk!(m32.Case) goals:x review_date:d state:e(ACTIVE_PLAN|REVIEWED|COMPLETED)", sens={"goals": "discipline.case.view"}, sread=True),
    M("FollowUp", "case:fk!(m32.Case) due_date:d! done:b note:x assignee:acct", sens={"note": "discipline.case.view"}, filters="case done"),
    M("CaseEvidence", "case:fk!(m32.Case) title:c160 file:f restricted:b", sread=True),
    M("Appeal", "case:fk(m32.Case) suspension:fk(m08.StudentSuspension) reason:x state:e(SUBMITTED|UNDER_REVIEW|UPHELD|DISMISSED)", sens={"reason": "discipline.case.view"}, sread=True,
      wf={"SUBMITTED": ["UNDER_REVIEW"], "UNDER_REVIEW": ["UPHELD", "DISMISSED"], "UPHELD": [], "DISMISSED": []}, act={"uphold": ("UPHELD", "approve"), "dismiss": ("DISMISSED", "approve")}),
    M("PositivePoint", "student:fk!(m08.Student) house:fk(m06.House) points:i reason:c200 awarded_by:acct", scope="student__account", filters="student house"),
    M("Award", "student:fk!(m08.Student) title:c160! date:d note:c200", scope="student__account"),
    M("ParentMeeting", "case:fk(m32.Case) student:fk(m08.Student) scheduled_at:dt outcome:x state:e(SCHEDULED|HELD|CANCELLED)", sens={"outcome": "discipline.case.view"}),
]}

MODULES["m33_lms"] = {"models": [
    M("Course", "title:c200! subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) enrolment_mode:e(AUTO|MANUAL) state:e(DRAFT|PUBLISHED|ARCHIVED_COURSE) teacher:fk(m10.StaffRecord) description:t cover:f",
      search="title", filters="subject school_class state", wf={"DRAFT": ["PUBLISHED"], "PUBLISHED": ["ARCHIVED_COURSE", "DRAFT"], "ARCHIVED_COURSE": []}, act={"publish": ("PUBLISHED", "update"), "archive": ("ARCHIVED_COURSE", "update")},
      stats={"published": {"state": "PUBLISHED"}, "drafts": {"state": "DRAFT"}}, tabs={"modules": ("m33.CourseModule", "course"), "enrolments": ("m33.CourseEnrolment", "course"), "quizzes": ("m33.Quiz", "course"), "live": ("m33.LiveClass", "course")}),
    M("CourseModule", "course:fk!(m33.Course) title:c200! order:i", tabs={"lessons": ("m33.LmsLesson", "module")}),
    M("LmsLesson", "module:fk!(m33.CourseModule) title:c200! kind:e(TEXT|PDF|AUDIO|VIDEO|LIVE) content_version:i body:t file:f duration_s:i order:i"),
    M("ContentVersion", "lesson:fk!(m33.LmsLesson) version_no:i body:t file:f created_by_account:acct"),
    M("CourseEnrolment", "course:fk!(m33.Course) student:fk!(m08.Student) state:e(ACTIVE|COMPLETED|DROPPED) progress:n", scope="student__account", filters="course student state", unique=[("course", "student")]),
    M("LessonProgress", "enrolment:fk!(m33.CourseEnrolment) lesson:fk!(m33.LmsLesson) completed:b last_position:i", sync=True),
    M("Quiz", "course:fk!(m33.Course) title:c200! max_score:n assessment:fk(m18.Assessment) state:e(DRAFT|PUBLISHED|CLOSED) time_limit_min:i", wf={"DRAFT": ["PUBLISHED"], "PUBLISHED": ["CLOSED"], "CLOSED": []}, act={"publish": ("PUBLISHED", "update")}, tabs={"questions": ("m33.QuizQuestion", "quiz")}),
    M("QuizQuestion", "quiz:fk!(m33.Quiz) text:t! kind:e(MCQ|TRUE_FALSE|SHORT) options:l answer:j points:n order:i"),
    M("QuizAttempt", "quiz:fk!(m33.Quiz) student:fk!(m08.Student) answers:j score:n? state:e(IN_PROGRESS|SUBMITTED|MARKED) started_at:dt submitted_at:dt", scope="student__account", sync=True),
    M("LiveClass", "course:fk!(m33.Course) title:c200 provider:c60 join_url:c500 start_at:dt end_at:dt recording:f"),
    M("CourseCertificate", "enrolment:fk!(m33.CourseEnrolment) number:c60 qr_token:c64 issued_on:d"),
    M("OfflinePackage", "course:fk!(m33.Course) version_no:i file:f size_bytes:i"),
]}

MODULES["m34_community"] = {"models": [
    M("Community", "name:c160! kind:e(SCHOOL|CLASS|HOUSE|PTA|COMMITTEE|SPECIAL|CUSTOM) school_class:fk(m11.SchoolClass) house:fk(m06.House) rules:t state:e(ACTIVE_C|ARCHIVED_C) auto_membership:b",
      search="name", filters="kind", tabs={"members": ("m34.CommunityMember", "community"), "posts": ("m34.Post", "community"), "meetings": ("m34.PtaMeeting", "community"), "projects": ("m34.Project", "community"), "knowledge": ("m34.KnowledgeArticle", "community")}),
    M("CommunityMember", "community:fk!(m34.Community) account:acct! role:e(MEMBER|MODERATOR|OFFICER|ADMIN) member_state:e(ACTIVE|MUTED|REMOVED) rules_accepted:b", filters="community account", unique=[("community", "account")], scope="account"),
    M("Post", "community:fk!(m34.Community) author:acct kind:e(POST|OFFICIAL|POLL|PROPOSAL|QUESTION) body:t! visibility:e(VISIBLE|HIDDEN|FLAGGED) pinned:b", search="body", filters="community kind visibility", scope="author"),
    M("PostComment", "post:fk!(m34.Post) author:acct body:t!"),
    M("Poll", "post:fk!(m34.Post) options:l closes_at:dt multiple:b"),
    M("PollVote", "poll:fk!(m34.Poll) account:acct option:c120", unique=[("poll", "account")]),
    M("Proposal", "community:fk!(m34.Community) title:c200! body:t state:e(DRAFT|OPEN|VOTING|APPROVED|REJECTED|ARCHIVED_P) voting_ends_at:dt eligibility:j proposed_by:acct",
      wf={"DRAFT": ["OPEN"], "OPEN": ["VOTING", "ARCHIVED_P"], "VOTING": ["APPROVED", "REJECTED"], "APPROVED": ["ARCHIVED_P"], "REJECTED": ["ARCHIVED_P"], "ARCHIVED_P": []},
      act={"open": ("OPEN", "update"), "start_voting": ("VOTING", "approve"), "approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}, tabs={"votes": ("m34.Vote", "proposal")}),
    M("Vote", "proposal:fk!(m34.Proposal) account:acct choice:e(YES|NO|ABSTAIN)", unique=[("proposal", "account")], scope="account"),
    M("PtaMeeting", "community:fk!(m34.Community) event:fk(m31.Event) title:c200 agenda:l minutes:t state:e(PLANNED|HELD|MINUTES_PUBLISHED|CANCELLED)", wf={"PLANNED": ["HELD", "CANCELLED"], "HELD": ["MINUTES_PUBLISHED"], "MINUTES_PUBLISHED": [], "CANCELLED": []}, tabs={"actions": ("m34.ActionItem", "meeting")}),
    M("ActionItem", "meeting:fk!(m34.PtaMeeting) title:c200! owner:acct due_date:d state:e(OPEN|DONE|CANCELLED)"),
    M("Project", "community:fk!(m34.Community) title:c200! description:t budget_kobo:m raised_kobo:m state:e(PLANNED|ACTIVE|COMPLETED|CANCELLED)", tabs={"contributions": ("m34.Contribution", "project")}),
    M("Contribution", "project:fk!(m34.Project) account:acct amount_kobo:m! reference:c120 state:e(PENDING|CONFIRMED|FAILED)", doc="PTA ledger - separate from Fees and Sales."),
    M("ModerationAction", "post:fk(m34.Post) community:fk(m34.Community) moderator:acct action:c40 reason:t"),
    M("Survey", "community:fk(m34.Community) title:c200! questions:l state:e(DRAFT|OPEN|CLOSED) responses:l"),
    M("KnowledgeArticle", "community:fk(m34.Community) title:c200! body:t state:e(DRAFT|PUBLISHED) official:b", search="title body", filters="community state", doc="Q&A answers only from published official articles."),
    M("ContentReport", "post:fk(m34.Post) reporter:acct reason:t state:e(OPEN|ACTIONED|DISMISSED)"),
]}

MODULES["m35_command_center"] = {"models": [
    M("Task", "title:c200! source:c60 source_id:c40 assignee:acct due_at:dt state:e(OPEN|DONE|CANCELLED) priority:e(NORMAL|HIGH|URGENT) detail:t", search="title", filters="assignee state priority source", scope="assignee",
      wf={"OPEN": ["DONE", "CANCELLED"], "DONE": ["OPEN"], "CANCELLED": []}, act={"done": ("DONE", "update"), "cancel": ("CANCELLED", "update")}, stats={"open": {"state": "OPEN"}}),
    M("Alert", "kind:c60 severity:e(CRITICAL|HIGH|MEDIUM|LOW) title:c200! detail:t resource_type:c60 resource_id:c40 state:e(OPEN|ACKNOWLEDGED|RESOLVED)", filters="kind severity state",
      wf={"OPEN": ["ACKNOWLEDGED", "RESOLVED"], "ACKNOWLEDGED": ["RESOLVED"], "RESOLVED": []}, act={"acknowledge": ("ACKNOWLEDGED", "update"), "resolve": ("RESOLVED", "update")}, stats={"open": {"state": "OPEN"}, "critical": {"severity": "CRITICAL", "state": "OPEN"}}),
    M("Insight", "kind:c60 text:t data:j generated_on:d state:e(NEW|SEEN|DISMISSED)", doc="Patterns worth reviewing; facts, not judgments."),
    M("ApprovalRequest", "kind:c60! resource_type:c80 resource_id:c40 summary:c300 requester:acct approver:acct state:e(PENDING|APPROVED|REJECTED|RETURNED) note:t decided_at:dt", filters="kind state requester",
      wf={"PENDING": ["APPROVED", "REJECTED", "RETURNED"], "APPROVED": [], "REJECTED": [], "RETURNED": ["PENDING"]}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve"), "return": ("RETURNED", "approve")}, stats={"pending": {"state": "PENDING"}}),
    M("ExceptionItem", "kind:c60! detail:t resource_type:c80 resource_id:c40 state:e(OPEN|RESOLVED|IGNORED)", filters="kind state", wf={"OPEN": ["RESOLVED", "IGNORED"], "RESOLVED": [], "IGNORED": ["OPEN"]}, act={"resolve": ("RESOLVED", "update"), "ignore": ("IGNORED", "update")}),
    M("DailyBriefing", "date:d! kind:e(MORNING|END_OF_DAY) content:j state:e(DRAFT|REVIEWED|SHARED)"),
]}

MODULES["m37_automation"] = {"models": [
    M("NotificationTemplate", "kind:c60! lang:c5 title:c200 body:t channel:c20", unique=[("school", "kind", "lang", "channel")]),
    M("AutomationRule", "name:c160! trigger:c80! condition:j actions:l enabled:b last_run_at:dt cooldown_hours:i", filters="trigger enabled", search="name"),
    M("AutomationRun", "rule:fk!(m37.AutomationRule) state:e(OK|SKIPPED|FAILED) detail:j", filters="rule state"),
]}

MODULES["m38_analytics"] = {"models": [
    M("ScheduledReport", "name:c160! domain:c40! params:j schedule:c40 recipients:l last_run_at:dt active:b", filters="domain active"),
    M("ReportRun", "report:fk(m38.ScheduledReport) domain:c40 file:f state:e(DONE|FAILED) detail:j"),
]}

MODULES["m39_integrations"] = {"models": [
    M("ApiKey", "name:c120! prefix:c12 key_hash:c64 scopes:l last_used_at:dt revoked_at:dt", sens={"key_hash": "integrations.api_key.update"}),
    M("WebhookEndpoint", "url:c500! secret:c80 events:l active:b description:c200", sens={"secret": "integrations.webhook_endpoint.update"}),
]}

MODULES["m40_security"] = {"models": [
    M("RetentionPolicy", "resource:c80! days:i action:e(ARCHIVE|DELETE) enabled:b"),
    M("DataExportRequest", "student:fk(m08.Student) person:acct state:e(REQUESTED|APPROVED|READY|REJECTED) file:f reason:t",
      wf={"REQUESTED": ["APPROVED", "REJECTED"], "APPROVED": ["READY"], "READY": [], "REJECTED": []}, act={"approve": ("APPROVED", "approve"), "reject": ("REJECTED", "approve")}),
]}

MODULES["m42_sync"] = {"models": [
    M("SyncDevice", "account:acct device_id:c120! label:c120 last_pull_at:dt last_push_at:dt pending_count:i", unique=[("school", "account", "device_id")]),
    M("SyncMutation", "device:c120 client_mutation_id:c120! resource:c80! op:e(CREATE|UPDATE) record_id:c40 payload:j base_version:i result_state:e(APPLIED|CONFLICT|REJECTED) result:j", unique=[("school", "client_mutation_id")]),
]}
