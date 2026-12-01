# DATA MODEL (table-driven modules)

Every school-owned table has `school_id`, `status` (ACTIVE/RESTRICTED/SUSPENDED/ARCHIVED), `version`, `created_by`, timestamps. Hand-written models (identity, memberships, schools, owner console, teachers center, results, assessment extras, notifications, outbox, AI) are described in DECISIONS.md and the code.


## m06_foundation

- **Campus** (school): `name:c120! code:c20 address:t phone:c25 is_main:b`
- **AcademicSession** (school): `name:c40! start_date:d end_date:d is_current:b`
- **Term** (school): `session:fk!(m06.AcademicSession) name:c40! start_date:d end_date:d resumption_date:d exam_start:d exam_end:d result_deadline:d publish_date:d fee_deadline:d is_current:b`
- **Holiday** (school): `term:fk(m06.Term) name:c120! start_date:d end_date:d`
- **Level** (school): `name:c60! order:i campus:fk(m06.Campus)`
- **Department** (school): `name:c100! code:c20 head:acct`
- **House** (school): `name:c60! color:c20 motto:c160`
- **Building** (school): `name:c100! campus:fk(m06.Campus)`
- **Room** (school): `name:c60! building:fk(m06.Building) capacity:i room_type:c40`
- **CalendarEntry** (school): `title:c160! kind:c40 start_date:d! end_date:d all_day:b term:fk(m06.Term) description:t`
- **GradingSystem** (school): `name:c80! is_default:b bands:l gpa_enabled:b config:j`
- **AttendanceRule** (school): `name:c80! late_counts_as_present:b excused_counts_as_present:b statuses:l periods:l min_attendance_pct:n is_default:b config:j`
- **PromotionRule** (school): `name:c80! criteria:j requires_approval:b min_attendance_pct:n min_average:n`
- **FeeRule** (school): `name:c80! config:j`
- **ApprovalRule** (school): `name:c80! resource:c80! steps:l enabled:b`
- **CustomField** (school): `name:c80! resource:c80! field_type:c20 options:l required:b`
- **CustomStatus** (school): `resource:c80! code:c40! label:c80 order:i`
- **MigrationJob** (school): `source:c40 state:e(UPLOADED|MAPPED|VALIDATED|PREVIEWED|CONFIRMED|IMPORTED|FAILED) target:c60 file:f mapping:j report:j duplicates:l`
- **SchoolGroupLink** (school): `name:c120! note:t`

## m07_admissions

- **AdmissionApplication** (school): `application_no:c40 state:e(SUBMITTED|VALIDATED|DUPLICATE_REVIEW|SCREENING|APPROVED|REJECTED|ENROLLED) first_name:c80! last_name:c80! other_names:c80 dob:d gender:c10 class_applied:fk(m11.SchoolClass) session:fk(m06.AcademicSession) parent_name:c120 parent_phone:c25 parent_email:c120 address:t previous_school:c160 documents:l duplicate_hints:l screening_score:n? decision_reason:t student:fk(m08.Student) source:c20`
- **EntranceExam** (school): `name:c120! date:d max_score:n pass_mark:n class_level:fk(m06.Level)`
- **ScreeningResult** (school): `application:fk!(m07.AdmissionApplication) kind:c40 score:n? notes:t exam:fk(m07.EntranceExam)`
- **Interview** (school): `application:fk!(m07.AdmissionApplication) scheduled_at:dt interviewer:acct notes:t outcome:c40`

## m08_students

- **Student** (school): `student_id:c40 admission_no:c60 first_name:c80! last_name:c80! other_names:c80 dob:d gender:c10 photo:f state_of_origin:c60 religion:c40 address:t current_class:fk(m11.SchoolClass) lifecycle:e(ENROLLED|APPLICANT|SUSPENDED|TRANSFERRED|WITHDRAWN|GRADUATED) admitted_on:d has_medical_alert:b qr_token:c64 previous_school:c160 phone:c25 account:acct`
- **Enrollment** (school): `student:fk!(m08.Student) session:fk(m06.AcademicSession) school_class:fk(m11.SchoolClass) enrolled_on:d state:e(ACTIVE|PROMOTED|REPEATED|TRANSFERRED|WITHDRAWN|GRADUATED)`
- **StudentTransfer** (school): `student:fk!(m08.Student) direction:e(OUT|IN) other_school:c160 reason:t state:e(REQUESTED|CLEARANCE|APPROVED|COMPLETED|REJECTED) clearance:j`
- **StudentTimelineEvent** (school): `student:fk!(m08.Student) kind:c40 note:t occurred_at:dt`
- **DuplicateStudentSuspect** (school): `student_a:fk!(m08.Student) student_b:fk!(m08.Student) score:n state:e(OPEN|CONFIRMED_DUPLICATE|DISMISSED)`
- **StudentSuspension** (school): `student:fk!(m08.Student) reason:t start_date:d end_date:d state:e(PROPOSED|APPROVED|ACTIVE|ENDED|REVOKED) approved_by:acct`
- **GraduationRecord** (school): `student:fk!(m08.Student) session:fk(m06.AcademicSession) graduated_on:d certificate_no:c60`

## m09_family

- **Family** (platform): `name:c160! primary_account:acct note:t`
- **FamilyMember** (platform): `family:fk!(m09.Family) account:acct full_name:c160 relationship:e(FATHER|MOTHER|GUARDIAN|STEP_PARENT|GRANDPARENT|CAREGIVER|OTHER) phone:c25 is_primary:b`
- **StudentGuardian** (school): `student:fk!(m08.Student) guardian_account:acct family_member:c36 relationship:e(FATHER|MOTHER|GUARDIAN|STEP_PARENT|GRANDPARENT|CAREGIVER|EMERGENCY_CONTACT|OTHER) permissions:j state:e(PENDING|LINKED|REJECTED|REMOVED) is_primary:b verified_by:acct`
- **LinkRequest** (school): `student:fk(m08.Student) requester:acct relationship:c40 student_ref:c80 school_code:c10 state:e(SUBMITTED|OTP_VERIFIED|MATCHED|NEEDS_SCHOOL_REVIEW|APPROVED|REJECTED) match_fields:j note:t`
- **FamilyLinkToken** (school): `student:fk!(m08.Student) token_hash:c64 expires_at:dt used_at:dt created_by_account:acct`
- **LinkHistory** (school): `student:fk(m08.Student) family_account:acct event:c60 detail:j`
- **RelationshipDispute** (school): `student:fk!(m08.Student) claimant_a:acct claimant_b:acct state:e(OPEN|UNDER_REVIEW|RESOLVED) resolution:t`
- **PortalAccess** (school): `account:acct! portal_enabled:b parent_access:b student_access:b level:e(ACTIVE|RESTRICTED|SUSPENDED|ARCHIVED) reason:t suspended_until:dt requires_admin_approval:b total_suspensions:i total_restorations:i last_suspended_at:dt last_restored_at:dt restricted_features:l`
- **PortalAccessEvent** (school): `access:fk!(m09.PortalAccess) account:acct action:e(SUSPENDED|RESTRICTED|RESTORED|ARCHIVED|AUTO_EXPIRED) reason:t duration_days:i start_at:dt end_at:dt acted_by:acct restore_reason:t`
- **PortalSettings** (school): `portal_on:b parent_access_on:b student_access_on:b messaging_on:b payments_on:b results_on:b attendance_on:b`

## m10_staff

- **StaffRecord** (school): `staff_no:c60 account:acct full_name:c160! position:c100 department:fk(m06.Department) campus:fk(m06.Campus) employment_type:e(FULL_TIME|PART_TIME|TEMPORARY|CONTRACT) state:e(PENDING|ACTIVE|ON_LEAVE|SUSPENDED|EXITED) hired_on:d contract_end:d qualifications:l phone:c25 email:c120 photo:f is_teacher:b`
- **EmploymentHistory** (school): `staff:fk!(m10.StaffRecord) title:c120 start_date:d end_date:d note:t`
- **StaffDocument** (school): `staff:fk!(m10.StaffRecord) doc_type:c60 title:c160 file:f expires_on:d verified:b`
- **LeaveType** (school): `name:c80! days_per_year:i paid:b`
- **LeaveRequest** (school): `staff:fk!(m10.StaffRecord) leave_type:fk(m10.LeaveType) start_date:d! end_date:d! reason:t state:e(PENDING|APPROVED|REJECTED|CANCELLED) decided_by:acct`
- **LeaveBalance** (school): `staff:fk!(m10.StaffRecord) leave_type:fk(m10.LeaveType) year:i entitled:n used:n`
- **TeacherAssignment** (school): `staff:fk!(m10.StaffRecord) school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) session:fk(m06.AcademicSession) term:fk(m06.Term)`
- **SubstituteAssignment** (school): `original:fk(m10.StaffRecord) substitute:fk(m10.StaffRecord) date:d lesson_ref:c36 reason:t`
- **StaffTask** (school): `staff:fk(m10.StaffRecord) title:c200! due_date:d state:e(OPEN|DONE|CANCELLED)`
- **PerformanceReview** (school): `staff:fk!(m10.StaffRecord) period:c40 rating:n? notes:x reviewer:acct`
- **CpdRecord** (school): `staff:fk!(m10.StaffRecord) title:c200! provider:c120 completed_on:d hours:n file:f`

## m11_classes

- **SchoolClass** (school): `name:c80! level:fk(m06.Level) section:c20 session:fk(m06.AcademicSession) campus:fk(m06.Campus) room:fk(m06.Room) class_teacher:fk(m10.StaffRecord) assistant_teacher:fk(m10.StaffRecord) capacity:i department:fk(m06.Department)`
- **ClassGroup** (school): `name:c120! purpose:c160 kind:e(CUSTOM|HIFZ|TAJWEED|QURAN|COMPETITION|REMEDIAL|SPECIAL|UMMUHAT) teacher:fk(m10.StaffRecord) session:fk(m06.AcademicSession)`
- **GroupMember** (school): `group:fk!(m11.ClassGroup) student:fk(m08.Student) account:acct joined_on:d`

## m12_curriculum

- **Subject** (school): `name:c160! code:c30 kind:e(SUBJECT|BOOK|COURSE|PROGRAM|CUSTOM) department:fk(m06.Department) description:t max_score:n pass_mark:n credit:n result_rule:fk(m19.ResultRule) author:c120`
- **ClassSubject** (school): `school_class:fk!(m11.SchoolClass) subject:fk!(m12.Subject) teacher:fk(m10.StaffRecord) session:fk(m06.AcademicSession) term:fk(m06.Term) periods_per_week:i`
- **Chapter** (school): `subject:fk!(m12.Subject) title:c200! order:i description:t`
- **Topic** (school): `chapter:fk!(m12.Chapter) title:c200! order:i objectives:t pages:c40`
- **LearningObjective** (school): `topic:fk!(m12.Topic) text:t`
- **CurriculumProgress** (school): `class_subject:fk!(m12.ClassSubject) topic:fk(m12.Topic) state:e(NOT_STARTED|IN_PROGRESS|COMPLETED|SKIPPED|RESCHEDULED) updated_by:acct`
- **CurriculumImport** (school): `source:c40 file:f state:e(UPLOADED|MAPPED|IMPORTED|FAILED) report:j`

## m13_lessons

- **Lesson** (school): `school_class:fk!(m11.SchoolClass) subject:fk(m12.Subject) topic:fk(m12.Topic) teacher:fk(m10.StaffRecord) date:d! start_time:c10 pages:c60 notes:t homework:t state:e(PENDING_RECORD|SCHEDULED|COMPLETED|CANCELLED|RESCHEDULED) cancel_reason:t transcript:t summary:t source:c20 present_count:i absent_count:i`
- **LessonAudio** (school): `lesson:fk!(m13.Lesson) file:f! duration_s:i purpose:e(CLASS|STUDENT) student:fk(m08.Student) visibility:e(STAFF|PARENTS|STUDENTS) allow_download:b expires_at:dt transcript_status:e(NONE|QUEUED|DONE|FAILED) transcript:t summary:t recorded_by:acct`
- **LessonVoiceEntry** (school): `transcript:t! parsed:j state:e(PROPOSED|CONFIRMED|DISCARDED) lesson:fk(m13.Lesson)`

## m14_hifz

- **HifzTarget** (school): `name:c120! unit:e(AYAT|PAGES|LINES|JUZ) daily_target:n school_class:fk(m11.SchoolClass) group:fk(m11.ClassGroup) student:fk(m08.Student) active:b`
- **HifzSession** (school): `date:d! teacher:fk(m10.StaffRecord) school_class:fk(m11.SchoolClass) group:fk(m11.ClassGroup) session_type:c40 state:e(OPEN|COMPLETED)`
- **HifzRecord** (school): `student:fk!(m08.Student) session:fk(m14.HifzSession) teacher:fk(m10.StaffRecord) date:d! kind:e(NEW|REVISION|SABQI|SABQI_NEAR|MANZIL) surah:c80 start_ayah:i end_ayah:i start_page:i end_page:i juz:i score:n? max_score:n errors:i mistakes:l outcome:e(PASSED|PARTIAL|REVISION|ABSENT) notes:t audio:f target:n actual:n`
- **HifzProgress** (school): `student:fk!(m08.Student) current_juz:i current_surah:c80 completed_juz:n completion_pct:n revision_juz:n tajweed_pct:n updated_on:d`
- **HifzReview** (school): `record:fk!(m14.HifzRecord) reviewer:acct note:t result:c40`
- **KhatmahRecord** (school): `student:fk!(m08.Student) kind:e(HIFZ|TILAWAH) start_date:d completion_date:d teacher:fk(m10.StaffRecord) certificate_no:c60 assessment:t`

## m15_attendance

- **AttendanceSession** (school): `kind:e(GENERAL|LESSON|EVENT|TEACHER|STAFF|TRANSPORT) school_class:fk(m11.SchoolClass) lesson:fk(m13.Lesson) event:fk(m31.Event) trip:fk(m27.Trip) date:d! period:c40 taken_by:acct state:e(OPEN|SUBMITTED|LOCKED)`
- **AttendanceRecord** (school): `session:fk(m15.AttendanceSession) student:fk(m08.Student) staff:fk(m10.StaffRecord) date:d! status_code:e(PRESENT|ABSENT|LATE|EXCUSED|MEDICAL|OFFICIAL_LEAVE|HALF_DAY|LEFT_EARLY|NOT_RECORDED) method:e(MANUAL|QR|ID|PIN|BIOMETRIC|DEVICE|VOICE) note:c200 marked_at:dt`
- **AttendanceAlert** (school): `student:fk(m08.Student) kind:c40 detail:t state:e(OPEN|FOLLOWED_UP|RESOLVED)`

## m16_timetable

- **TimetablePeriod** (school): `name:c60! start:c8 end:c8 kind:e(LESSON|BREAK|LUNCH|ASSEMBLY|SALAH|MEETING|ACTIVITY|HIFZ|EXAM) order:i`
- **TimetableVersion** (school): `name:c120! term:fk(m06.Term) kind:e(CLASS|EXAM|HIFZ|ACTIVITY) state:e(DRAFT|APPROVED|PUBLISHED|SUPERSEDED) version_no:i effective_from:d`
- **TimetableSlot** (school): `version:fk!(m16.TimetableVersion) weekday:i! period:fk(m16.TimetablePeriod) school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) teacher:fk(m10.StaffRecord) room:fk(m06.Room) note:c160`
- **Substitution** (school): `slot:fk!(m16.TimetableSlot) date:d! substitute:fk(m10.StaffRecord) reason:t state:e(PROPOSED|CONFIRMED|CANCELLED)`
- **TimetableTemplate** (school): `name:c120! data:j`

## m17_assignments

- **Assignment** (school): `title:c200! school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) lesson:fk(m13.Lesson) teacher:fk(m10.StaffRecord) due_at:dt instructions:t submission_types:l max_score:n late_policy:j state:e(DRAFT|PUBLISHED|CLOSED) assessment:fk(m18.Assessment)`
- **AssignmentTarget** (school): `assignment:fk!(m17.Assignment) student:fk!(m08.Student)`
- **Submission** (school): `assignment:fk!(m17.Assignment) student:fk!(m08.Student) text:t file:f audio:f submitted_at:dt is_late:b state:e(NOT_SUBMITTED|SUBMITTED|MARKED|RETURNED|RESUBMIT) score:n? feedback:t plagiarism_hint:n?`

## m18_assessment

- **Assessment** (school): `title:c200! school_class:fk(m11.SchoolClass) subject:fk(m12.Subject) term:fk(m06.Term) component_key:c40 kind:e(TEST|QUIZ|ASSIGNMENT|CLASSWORK|PROJECT|PRACTICAL|CA|MIDTERM|EXAM) max_score:n! date:d state:e(DRAFT|OPEN|SCORES_ENTERED|CLOSED) source:e(MANUAL|LMS_QUIZ|ASSIGNMENT|IMPORT) teacher:fk(m10.StaffRecord)`
- **ScoreEntry** (school): `assessment:fk!(m18.Assessment) student:fk!(m08.Student) raw:n? score_status:e(OK|MISSING|ABSENT|EXEMPT|NOT_SUBMITTED) method:e(MANUAL|VOICE|EXCEL|OCR|IMPORT|LMS) note:c200 entered_by:acct`
- **ExamSchedule** (school): `name:c160! term:fk(m06.Term) start_date:d end_date:d state:e(DRAFT|PUBLISHED|CLOSED)`
- **ExamSitting** (school): `schedule:fk!(m18.ExamSchedule) subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) date:d start:c8 end:c8 room:fk(m06.Room) invigilator:fk(m10.StaffRecord) assessment:fk(m18.Assessment)`
- **ScoreImportJob** (school): `assessment:fk(m18.Assessment) source:e(EXCEL|OCR|API|VOICE) rows:l issues:l state:e(PROPOSED|CONFIRMED|DISCARDED)`

## m19_results

- **ResultRule** (school): `name:c120! version:c20 level:fk(m06.Level) subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) config:j is_active:b supersedes:fk(m19.ResultRule) grading_system:fk(m06.GradingSystem) notes:t`
- **ReportComment** (school): `student:fk!(m08.Student) term:fk(m06.Term) kind:e(SUBJECT|FORM_TEACHER|PRINCIPAL) subject:fk(m12.Subject) text:t ai_drafted:b state:e(DRAFT|APPROVED) author:acct`

## m20_reports

- **ReportTemplate** (school): `name:c120! kind:e(REPORT_CARD|TRANSCRIPT|CERTIFICATE|BROADSHEET|RESULT_SHEET|ID_CARD|LETTER|STATEMENT) layout:j branding:j is_default:b active:b`
- **ReportCard** (school): `number:c60 student:fk!(m08.Student) term:fk(m06.Term) school_class:fk(m11.SchoolClass) template:fk(m20.ReportTemplate) state:e(DRAFT|APPROVED|PUBLISHED|REVISED) version_no:i data:j pdf:f qr_token:c64 approved_by:acct`
- **Transcript** (school): `number:c60 student:fk!(m08.Student) data:j state:e(DRAFT|ISSUED|REVOKED) pdf:f qr_token:c64 issued_on:d signed_by:acct`
- **Certificate** (school): `number:c60 student:fk(m08.Student) kind:c60! title:c160 issued_on:d data:j state:e(ISSUED|REVOKED) pdf:f qr_token:c64 staff:fk(m10.StaffRecord)`
- **BulkDocumentJob** (school): `kind:c40 params:j state:e(QUEUED|RUNNING|DONE|FAILED) total:i done:i file:f`

## m21_fees

- **FeeType** (school): `name:c120! category:c40 taxable:b`
- **FeeStructure** (school): `name:c160! school_class:fk(m11.SchoolClass) level:fk(m06.Level) session:fk(m06.AcademicSession) term:fk(m06.Term) active:b`
- **FeeStructureItem** (school): `structure:fk!(m21.FeeStructure) fee_type:fk(m21.FeeType) description:c160 amount:m!`
- **Discount** (school): `name:c120! kind:e(PERCENT|FIXED|SIBLING|SCHOLARSHIP|WAIVER) value:n active:b requires_approval:b`
- **StudentDiscount** (school): `student:fk!(m08.Student) discount:fk(m21.Discount) term:fk(m06.Term) state:e(PENDING|APPROVED|REJECTED) note:t`
- **Invoice** (school): `number:c60 student:fk!(m08.Student) session:fk(m06.AcademicSession) term:fk(m06.Term) total_kobo:m paid_kobo:m discount_kobo:m currency:c3 state:e(DRAFT|ISSUED|PARTIAL|PAID|OVERDUE|CANCELLED|WRITTEN_OFF) due_date:d issued_on:d`
- **InvoiceLine** (school): `invoice:fk!(m21.Invoice) fee_type:fk(m21.FeeType) description:c200 amount_kobo:m`
- **Instalment** (school): `invoice:fk!(m21.Invoice) due_date:d amount_kobo:m paid_kobo:m state:e(PENDING|PARTIAL|PAID|OVERDUE)`
- **Payment** (school): `number:c60 invoice:fk(m21.Invoice) student:fk(m08.Student) amount_kobo:m! method:e(CASH|BANK|TRANSFER|ONLINE|POS) reference:c120 gateway:c30 state:e(PENDING|VERIFIED|FAILED|REVERSED) paid_at:dt verified_by:acct payer_account:acct raw:j`
- **Receipt** (school): `number:c60 payment:fk!(m21.Payment) student:fk(m08.Student) amount_kobo:m issued_on:d pdf:f qr_token:c64`
- **Refund** (school): `payment:fk!(m21.Payment) amount_kobo:m! reason:t state:e(REQUESTED|APPROVED|REJECTED|PAID) approved_by:acct`
- **WriteOff** (school): `invoice:fk!(m21.Invoice) amount_kobo:m! reason:t state:e(REQUESTED|APPROVED|REJECTED)`
- **PaymentDispute** (school): `student:fk(m08.Student) payment:fk(m21.Payment) amount_kobo:m reference:c120 evidence:f description:t state:e(OPEN|INVESTIGATING|RESOLVED|REJECTED) resolution:t`
- **LedgerAccount** (school): `code:c20! name:c120! kind:e(ASSET|LIABILITY|INCOME|EXPENSE|EQUITY) module:c30`
- **JournalEntry** (school): `date:d! memo:c200 source:c40 source_id:c40 balanced:b`
- **JournalLine** (school): `entry:fk!(m21.JournalEntry) account:fk!(m21.LedgerAccount) debit_kobo:m credit_kobo:m`

## m22_sales

- **Customer** (school): `name:c160! phone:c25 kind:e(STUDENT|PARENT|STAFF|EXTERNAL) student:fk(m08.Student) account:acct`
- **Sale** (school): `number:c60 customer:fk(m22.Customer) student:fk(m08.Student) customer_name:c160 kind:e(STUDENT|PARENT|STAFF|EXTERNAL) total_kobo:m discount_kobo:m paid_kobo:m method:e(CASH|TRANSFER|POS|ONLINE|ACCOUNT) state:e(OPEN|COMPLETED|RETURNED|VOID) store:fk(m23.Store) cashier:acct completed_at:dt`
- **SaleLine** (school): `sale:fk!(m22.Sale) product:fk!(m23.Product) quantity:n! unit_price_kobo:m discount_kobo:m`
- **SaleReturn** (school): `sale:fk!(m22.Sale) reason:t amount_kobo:m state:e(REQUESTED|APPROVED|REJECTED|REFUNDED) lines:l`
- **CashUp** (school): `date:d! cashier:acct expected_kobo:m counted_kobo:m variance_kobo:m state:e(OPEN|SUBMITTED|APPROVED) note:t`

## m23_inventory

- **Store** (school): `name:c120! campus:fk(m06.Campus) keeper:acct is_sales_point:b`
- **ProductCategory** (school): `name:c120! parent:fk(m23.ProductCategory)`
- **Product** (school): `sku:c60 name:c160! category:fk(m23.ProductCategory) unit:c20 price_kobo:m cost_kobo:m reorder_level:n barcode:c80 qr_token:c64 photo:f sellable:b`
- **StockLevel** (school): `store:fk!(m23.Store) product:fk!(m23.Product) quantity:n`
- **StockMovement** (school): `store:fk!(m23.Store) product:fk!(m23.Product) kind:e(RECEIVE|ISSUE|SOLD|ADJUST|TRANSFER_IN|TRANSFER_OUT|RETURN) quantity:n! reference:c80 note:c200 actor:acct`
- **StockTransfer** (school): `from_store:fk!(m23.Store) to_store:fk!(m23.Store) state:e(REQUESTED|APPROVED|IN_TRANSIT|RECEIVED|REJECTED) lines:l`
- **StockCount** (school): `store:fk!(m23.Store) date:d state:e(OPEN|SUBMITTED|APPROVED) note:t`
- **StockCountLine** (school): `count:fk!(m23.StockCount) product:fk!(m23.Product) expected:n counted:n variance:n`
- **Supplier** (school): `name:c160! phone:c25 email:c120 address:t`
- **PurchaseRequest** (school): `number:c60 supplier:fk(m23.Supplier) store:fk(m23.Store) state:e(DRAFT|SUBMITTED|APPROVED|ORDERED|RECEIVED|REJECTED) total_kobo:m lines:l requested_by:acct`

## m24_payroll

- **SalaryStructure** (school): `name:c120! earnings:l deductions:l`
- **StaffSalary** (school): `staff:fk!(m10.StaffRecord) structure:fk(m24.SalaryStructure) basic_kobo:m allowances:l deductions:l bank_name:c80 account_no:x effective_from:d`
- **PayRun** (school): `period:c40! state:e(DRAFT|CALCULATING|UNDER_REVIEW|APPROVED|PROCESSED|PAID|LOCKED) gross_kobo:m deductions_kobo:m net_kobo:m staff_count:i frequency:c20`
- **PayRunLine** (school): `run:fk!(m24.PayRun) staff:fk!(m10.StaffRecord) gross_kobo:m deductions_kobo:m net_kobo:m previous_net_kobo:m variance:j flags:l state:e(READY|REVIEW|PAID|FAILED)`
- **Payslip** (school): `number:c60 line:fk!(m24.PayRunLine) staff:fk(m10.StaffRecord) pdf:f qr_token:c64`
- **SalaryAdvance** (school): `staff:fk!(m10.StaffRecord) amount_kobo:m! months:i balance_kobo:m state:e(REQUESTED|APPROVED|REPAYING|CLEARED|REJECTED)`
- **PayrollAdjustment** (school): `run:fk(m24.PayRun) staff:fk(m10.StaffRecord) kind:c40 amount_kobo:m reason:t state:e(REQUESTED|APPROVED|REJECTED)`
- **OvertimeRecord** (school): `staff:fk!(m10.StaffRecord) date:d hours:n rate_kobo:m kind:c40 state:e(PENDING|APPROVED|REJECTED)`

## m25_communication

- **Announcement** (school): `title:c200! body:t! audience:j priority:e(NORMAL|IMPORTANT|URGENT) channels:l publish_at:dt expires_at:dt requires_ack:b state:e(DRAFT|SCHEDULED|SENT|EXPIRED) sender:acct attachments:l recipients_count:i`
- **AnnouncementReceipt** (school): `announcement:fk!(m25.Announcement) account:acct delivered_at:dt read_at:dt acknowledged_at:dt`
- **MessageThread** (school): `subject:c200! kind:e(DIRECT|COMPLAINT|FEEDBACK|REQUEST) student:fk(m08.Student) started_by:acct participants:l state:e(OPEN|CLOSED|ARCHIVED_THREAD) escalation_level:i`
- **Message** (school): `thread:fk!(m25.MessageThread) sender:acct body:t! internal:b attachments:l read_by:l`
- **RequestCategory** (school): `name:c120! form_schema:j department:fk(m06.Department) sla_hours:i default_assignee:acct active:b`
- **Request** (school): `number:c60 category:fk(m25.RequestCategory) student:fk(m08.Student) requester:acct subject:c200 form_data:j state:e(SUBMITTED|RECEIVED|UNDER_REVIEW|NEEDS_INFORMATION|APPROVED|REJECTED|COMPLETED) assigned_to:acct department:fk(m06.Department) sla_due:dt priority:e(NORMAL|HIGH|URGENT) is_complaint:b anonymous:b satisfaction:c20 satisfaction_comment:t escalation_level:i attachments:l`
- **RequestNote** (school): `request:fk!(m25.Request) author:acct body:t! internal:b`
- **AvailabilitySlot** (school): `staff:fk(m10.StaffRecord) start_at:dt! end_at:dt! mode:e(PHYSICAL|PHONE|VIDEO) booked:b`
- **Appointment** (school): `requester:acct staff:fk(m10.StaffRecord) student:fk(m08.Student) slot:fk(m25.AvailabilitySlot) start_at:dt mode:e(PHYSICAL|PHONE|VIDEO) state:e(REQUESTED|APPROVED|REJECTED|COMPLETED|CANCELLED) purpose:t`
- **EmergencyAlert** (school): `title:c200! message:t! audience:j state:e(DRAFT|SENT) sent_at:dt sent_by:acct recipients_count:i`
- **EmergencyAck** (school): `alert:fk!(m25.EmergencyAlert) account:acct acknowledged_at:dt`
- **CommunicationTemplate** (school): `kind:c60! lang:c5 title:c200 body:t`

## m26_documents

- **DocumentType** (school): `name:c120! category:e(STUDENT|STAFF|SCHOOL|ACADEMIC) requires_verification:b expiry_alert_days:l retention_days:i`
- **Document** (school): `number:c60 doc_type:fk(m26.DocumentType) owner_kind:e(STUDENT|STAFF|SCHOOL|FAMILY) student:fk(m08.Student) staff:fk(m10.StaffRecord) title:c200! file:f state:e(PENDING|VERIFIED|REJECTED|EXPIRED|NEEDS_UPDATE|ARCHIVED_DOC) expires_on:d version_no:i supersedes:fk(m26.Document) verified_by:acct verified_at:dt verification_note:t ocr:j visibility:l qr_token:c64 legal_hold:b sensitivity:e(NORMAL|RESTRICTED)`
- **DocumentShare** (school): `document:fk!(m26.Document) kind:e(INTERNAL|PARENT_PORTAL|STUDENT_PORTAL|SECURE_LINK) token_hash:c64 expires_at:dt shared_with:acct revoked:b`
- **DigitalForm** (school): `name:c160! schema:j state:e(DRAFT|PUBLISHED|CLOSED) requires_signature:b`
- **FormSubmission** (school): `form:fk!(m26.DigitalForm) submitter:acct student:fk(m08.Student) data:j signature:fk(m26.Signature) state:e(SUBMITTED|REVIEWED|APPROVED|REJECTED)`
- **Signature** (school): `signer:acct signed_at:dt ip:c45 content_hash:c64 purpose:c80`
- **RetentionRule** (school): `doc_type:fk(m26.DocumentType) days:i action:e(ARCHIVE|DELETE) legal_hold_exempt:b`

## m27_transport

- **Vehicle** (school): `number:c40! plate:c30 vehicle_type:c40 capacity:i state:e(ACTIVE|MAINTENANCE|RETIRED) insurance_expiry:d registration_expiry:d inspection_expiry:d asset:fk(m30.Asset) route:fk(m27.Route)`
- **Driver** (school): `full_name:c160! staff:fk(m10.StaffRecord) phone:c25 license_no:c60 license_expiry:d state:e(ACTIVE|OFF_DUTY|SUSPENDED) is_assistant:b`
- **Route** (school): `name:c120! description:t fee_kobo:m active:b`
- **RouteStop** (school): `route:fk!(m27.Route) name:c120! latitude:n? longitude:n? pickup_time:c8 dropoff_time:c8 order:i`
- **StudentTransport** (school): `student:fk!(m08.Student) route:fk!(m27.Route) stop:fk(m27.RouteStop) active:b`
- **Trip** (school): `number:c60 route:fk(m27.Route) vehicle:fk(m27.Vehicle) driver:fk(m27.Driver) date:d! direction:e(MORNING|AFTERNOON) state:e(SCHEDULED|STARTED|IN_TRANSIT|COMPLETED|DELAYED|CANCELLED) delay_minutes:i`
- **TripLog** (school): `trip:fk!(m27.Trip) student:fk(m08.Student) event:e(PICKED_UP|ARRIVED|DROPPED_OFF|NOT_PICKED|WRONG_BUS|WRONG_STOP|UNAUTHORIZED_PICKUP) stop:fk(m27.RouteStop) method:e(QR|ID|MANUAL) at:dt`
- **AuthorizedPickup** (school): `student:fk!(m08.Student) name:c160! relationship:c60 phone:c25 pin_hash:c128 qr_token:c64 active:b`
- **FuelLog** (school): `vehicle:fk!(m27.Vehicle) date:d liters:n price_kobo:m odometer:i supplier:c120`
- **VehicleLocation** (school): `vehicle:fk!(m27.Vehicle) latitude:n! longitude:n! at:dt`

## m28_health

- **HealthProfile** (school): `student:fk!(m08.Student) blood_group:c8 allergies:x conditions:x medications:x emergency_contact:x notes:x`
- **ClinicVisit** (school): `student:fk!(m08.Student) visited_at:dt complaint:x treatment:x nurse:acct parent_notified:b referral:x`
- **HealthScreening** (school): `student:fk!(m08.Student) kind:c60 result:x date:d`
- **MedicalConsent** (school): `student:fk!(m08.Student) kind:c80 given_by:acct given_at:dt state:e(REQUESTED|GIVEN|DECLINED|WITHDRAWN)`
- **HealthIncident** (school): `student:fk!(m08.Student) severity:e(MINOR|MODERATE|SERIOUS|EMERGENCY) description:x state:e(REPORTED|ATTENDED|PARENT_NOTIFIED|CLOSED) reported_by:acct occurred_at:dt`
- **MedicalDocument** (school): `student:fk!(m08.Student) title:c160 file:f`

## m29_library

- **BookCategory** (school): `name:c120!`
- **Book** (school): `title:c200! author:c160 isbn:c30 category:fk(m29.BookCategory) publisher:c160 language:c40 is_digital:b file:f description:t cover:f`
- **BookCopy** (school): `book:fk!(m29.Book) barcode:c80 state:e(AVAILABLE|ISSUED|RESERVED|LOST|DAMAGED) shelf:c60`
- **LibraryMember** (school): `number:c60 kind:e(STUDENT|STAFF) student:fk(m08.Student) staff:fk(m10.StaffRecord) state:e(ACTIVE|BLOCKED)`
- **Loan** (school): `copy:fk!(m29.BookCopy) member:fk!(m29.LibraryMember) issued_on:d due_on:d returned_on:d renewals:i state:e(ISSUED|RETURNED|OVERDUE|LOST)`
- **Reservation** (school): `book:fk!(m29.Book) member:fk!(m29.LibraryMember) state:e(WAITING|READY|FULFILLED|CANCELLED)`
- **Fine** (school): `loan:fk(m29.Loan) member:fk(m29.LibraryMember) amount_kobo:m reason:c160 state:e(UNPAID|PAID|WAIVED)`

## m30_assets

- **AssetCategory** (school): `name:c120! depreciation_rate:n`
- **Asset** (school): `code:c60 name:c160! category:fk(m30.AssetCategory) serial_no:c80 location:c160 custodian:acct condition:e(NEW|GOOD|FAIR|POOR|DAMAGED) value_kobo:m purchase_date:d warranty_expiry:d qr_token:c64 state:e(ACTIVE|IN_REPAIR|DISPOSED|LOST|TRANSFER_PENDING) photo:f`
- **AssetAssignment** (school): `asset:fk!(m30.Asset) assignee:acct from_date:d to_date:d note:c200`
- **AssetTransfer** (school): `asset:fk!(m30.Asset) from_location:c160 to_location:c160 to_custodian:acct state:e(REQUESTED|APPROVED|REJECTED|COMPLETED)`
- **MaintenanceSchedule** (school): `asset:fk!(m30.Asset) task:c200 interval_days:i next_due:d active:b`
- **MaintenanceRequest** (school): `number:c60 asset:fk(m30.Asset) vehicle:fk(m27.Vehicle) issue:t priority:e(NORMAL|HIGH|URGENT) state:e(REPORTED|APPROVED|IN_PROGRESS|COMPLETED|REJECTED) cost_kobo:m vendor:c160 reported_by:acct due_date:d`
- **AssetDisposal** (school): `asset:fk!(m30.Asset) reason:t method:c80 state:e(REQUESTED|APPROVED|REJECTED|DISPOSED)`
- **AssetVerification** (school): `asset:fk!(m30.Asset) verified_by:acct condition:c40 note:t at:dt`

## m31_events

- **Event** (school): `number:c60 title:c200! kind:e(EVENT|SPORTS|COMPETITION|PTA|SEMINAR|EXCURSION|GRADUATION|ISLAMIC_PROGRAM|OTHER) start_at:dt! end_at:dt venue:c160 room:fk(m06.Room) audience:j capacity:i fee_kobo:m state:e(DRAFT|PENDING_APPROVAL|APPROVED|OPEN|ONGOING|COMPLETED|CANCELLED) organizer:acct budget_kobo:m requires_consent:b is_pta:b description:t`
- **EventRegistration** (school): `event:fk!(m31.Event) student:fk(m08.Student) account:acct state:e(REGISTERED|WAITLIST|CANCELLED|ATTENDED) paid:b checkin_at:dt qr_token:c64 consent_given:b`
- **EventResourceBooking** (school): `event:fk!(m31.Event) resource:c120 room:fk(m06.Room) start_at:dt end_at:dt`
- **EventTask** (school): `event:fk!(m31.Event) title:c200! assignee:acct state:e(OPEN|DONE|CANCELLED) due_date:d`
- **EventBudgetLine** (school): `event:fk!(m31.Event) item:c160 kind:e(EXPENSE|REVENUE) amount_kobo:m`
- **EventFeedback** (school): `event:fk!(m31.Event) account:acct rating:i comment:t anonymous:b`
- **EventMedia** (school): `event:fk!(m31.Event) title:c160 file:f`

## m32_discipline

- **SeverityLevel** (school): `name:c60! rank:i color:c20`
- **Case** (school): `number:c60 student:fk!(m08.Student) kind:e(DISCIPLINE|WELFARE|SAFEGUARDING) severity:fk(m32.SeverityLevel) state:e(REPORTED|RECEIVED|UNDER_REVIEW|FACTS_RECORDED|ACTION|SUPPORT_PLAN|FOLLOW_UP|RESOLVED|CLOSED) reporter:acct summary:x facts:x restricted:b safeguarding:b assigned_to:acct occurred_at:dt`
- **CaseNote** (school): `case:fk!(m32.Case) body:x author:acct`
- **CaseAction** (school): `case:fk!(m32.Case) kind:c60 description:x state:e(PROPOSED|APPROVED|DONE|CANCELLED) approved_by:acct`
- **SupportPlan** (school): `case:fk!(m32.Case) goals:x review_date:d state:e(ACTIVE_PLAN|REVIEWED|COMPLETED)`
- **FollowUp** (school): `case:fk!(m32.Case) due_date:d! done:b note:x assignee:acct`
- **CaseEvidence** (school): `case:fk!(m32.Case) title:c160 file:f restricted:b`
- **Appeal** (school): `case:fk(m32.Case) suspension:fk(m08.StudentSuspension) reason:x state:e(SUBMITTED|UNDER_REVIEW|UPHELD|DISMISSED)`
- **PositivePoint** (school): `student:fk!(m08.Student) house:fk(m06.House) points:i reason:c200 awarded_by:acct`
- **Award** (school): `student:fk!(m08.Student) title:c160! date:d note:c200`
- **ParentMeeting** (school): `case:fk(m32.Case) student:fk(m08.Student) scheduled_at:dt outcome:x state:e(SCHEDULED|HELD|CANCELLED)`

## m33_lms

- **Course** (school): `title:c200! subject:fk(m12.Subject) school_class:fk(m11.SchoolClass) enrolment_mode:e(AUTO|MANUAL) state:e(DRAFT|PUBLISHED|ARCHIVED_COURSE) teacher:fk(m10.StaffRecord) description:t cover:f`
- **CourseModule** (school): `course:fk!(m33.Course) title:c200! order:i`
- **LmsLesson** (school): `module:fk!(m33.CourseModule) title:c200! kind:e(TEXT|PDF|AUDIO|VIDEO|LIVE) content_version:i body:t file:f duration_s:i order:i`
- **ContentVersion** (school): `lesson:fk!(m33.LmsLesson) version_no:i body:t file:f created_by_account:acct`
- **CourseEnrolment** (school): `course:fk!(m33.Course) student:fk!(m08.Student) state:e(ACTIVE|COMPLETED|DROPPED) progress:n`
- **LessonProgress** (school): `enrolment:fk!(m33.CourseEnrolment) lesson:fk!(m33.LmsLesson) completed:b last_position:i`
- **Quiz** (school): `course:fk!(m33.Course) title:c200! max_score:n assessment:fk(m18.Assessment) state:e(DRAFT|PUBLISHED|CLOSED) time_limit_min:i`
- **QuizQuestion** (school): `quiz:fk!(m33.Quiz) text:t! kind:e(MCQ|TRUE_FALSE|SHORT) options:l answer:j points:n order:i`
- **QuizAttempt** (school): `quiz:fk!(m33.Quiz) student:fk!(m08.Student) answers:j score:n? state:e(IN_PROGRESS|SUBMITTED|MARKED) started_at:dt submitted_at:dt`
- **LiveClass** (school): `course:fk!(m33.Course) title:c200 provider:c60 join_url:c500 start_at:dt end_at:dt recording:f`
- **CourseCertificate** (school): `enrolment:fk!(m33.CourseEnrolment) number:c60 qr_token:c64 issued_on:d`
- **OfflinePackage** (school): `course:fk!(m33.Course) version_no:i file:f size_bytes:i`

## m34_community

- **Community** (school): `name:c160! kind:e(SCHOOL|CLASS|HOUSE|PTA|COMMITTEE|SPECIAL|CUSTOM) school_class:fk(m11.SchoolClass) house:fk(m06.House) rules:t state:e(ACTIVE_C|ARCHIVED_C) auto_membership:b`
- **CommunityMember** (school): `community:fk!(m34.Community) account:acct! role:e(MEMBER|MODERATOR|OFFICER|ADMIN) member_state:e(ACTIVE|MUTED|REMOVED) rules_accepted:b`
- **Post** (school): `community:fk!(m34.Community) author:acct kind:e(POST|OFFICIAL|POLL|PROPOSAL|QUESTION) body:t! visibility:e(VISIBLE|HIDDEN|FLAGGED) pinned:b`
- **PostComment** (school): `post:fk!(m34.Post) author:acct body:t!`
- **Poll** (school): `post:fk!(m34.Post) options:l closes_at:dt multiple:b`
- **PollVote** (school): `poll:fk!(m34.Poll) account:acct option:c120`
- **Proposal** (school): `community:fk!(m34.Community) title:c200! body:t state:e(DRAFT|OPEN|VOTING|APPROVED|REJECTED|ARCHIVED_P) voting_ends_at:dt eligibility:j proposed_by:acct`
- **Vote** (school): `proposal:fk!(m34.Proposal) account:acct choice:e(YES|NO|ABSTAIN)`
- **PtaMeeting** (school): `community:fk!(m34.Community) event:fk(m31.Event) title:c200 agenda:l minutes:t state:e(PLANNED|HELD|MINUTES_PUBLISHED|CANCELLED)`
- **ActionItem** (school): `meeting:fk!(m34.PtaMeeting) title:c200! owner:acct due_date:d state:e(OPEN|DONE|CANCELLED)`
- **Project** (school): `community:fk!(m34.Community) title:c200! description:t budget_kobo:m raised_kobo:m state:e(PLANNED|ACTIVE|COMPLETED|CANCELLED)`
- **Contribution** (school): `project:fk!(m34.Project) account:acct amount_kobo:m! reference:c120 state:e(PENDING|CONFIRMED|FAILED)`
- **ModerationAction** (school): `post:fk(m34.Post) community:fk(m34.Community) moderator:acct action:c40 reason:t`
- **Survey** (school): `community:fk(m34.Community) title:c200! questions:l state:e(DRAFT|OPEN|CLOSED) responses:l`
- **KnowledgeArticle** (school): `community:fk(m34.Community) title:c200! body:t state:e(DRAFT|PUBLISHED) official:b`
- **ContentReport** (school): `post:fk(m34.Post) reporter:acct reason:t state:e(OPEN|ACTIONED|DISMISSED)`

## m35_command_center

- **Task** (school): `title:c200! source:c60 source_id:c40 assignee:acct due_at:dt state:e(OPEN|DONE|CANCELLED) priority:e(NORMAL|HIGH|URGENT) detail:t`
- **Alert** (school): `kind:c60 severity:e(CRITICAL|HIGH|MEDIUM|LOW) title:c200! detail:t resource_type:c60 resource_id:c40 state:e(OPEN|ACKNOWLEDGED|RESOLVED)`
- **Insight** (school): `kind:c60 text:t data:j generated_on:d state:e(NEW|SEEN|DISMISSED)`
- **ApprovalRequest** (school): `kind:c60! resource_type:c80 resource_id:c40 summary:c300 requester:acct approver:acct state:e(PENDING|APPROVED|REJECTED|RETURNED) note:t decided_at:dt`
- **ExceptionItem** (school): `kind:c60! detail:t resource_type:c80 resource_id:c40 state:e(OPEN|RESOLVED|IGNORED)`
- **DailyBriefing** (school): `date:d! kind:e(MORNING|END_OF_DAY) content:j state:e(DRAFT|REVIEWED|SHARED)`

## m37_automation

- **NotificationTemplate** (school): `kind:c60! lang:c5 title:c200 body:t channel:c20`
- **AutomationRule** (school): `name:c160! trigger:c80! condition:j actions:l enabled:b last_run_at:dt cooldown_hours:i`
- **AutomationRun** (school): `rule:fk!(m37.AutomationRule) state:e(OK|SKIPPED|FAILED) detail:j`

## m38_analytics

- **ScheduledReport** (school): `name:c160! domain:c40! params:j schedule:c40 recipients:l last_run_at:dt active:b`
- **ReportRun** (school): `report:fk(m38.ScheduledReport) domain:c40 file:f state:e(DONE|FAILED) detail:j`

## m39_integrations

- **ApiKey** (school): `name:c120! prefix:c12 key_hash:c64 scopes:l last_used_at:dt revoked_at:dt`
- **WebhookEndpoint** (school): `url:c500! secret:c80 events:l active:b description:c200`

## m40_security

- **RetentionPolicy** (school): `resource:c80! days:i action:e(ARCHIVE|DELETE) enabled:b`
- **DataExportRequest** (school): `student:fk(m08.Student) person:acct state:e(REQUESTED|APPROVED|READY|REJECTED) file:f reason:t`

## m42_sync

- **SyncDevice** (school): `account:acct device_id:c120! label:c120 last_pull_at:dt last_push_at:dt pending_count:i`
- **SyncMutation** (school): `device:c120 client_mutation_id:c120! resource:c80! op:e(CREATE|UPDATE) record_id:c40 payload:j base_version:i result_state:e(APPLIED|CONFLICT|REJECTED) result:j`
