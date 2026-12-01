# WORKFLOWS (status machines)


### foundation.migration_job  (field `state`)

- UPLOADED -> MAPPED, FAILED
- MAPPED -> VALIDATED, FAILED
- VALIDATED -> PREVIEWED, MAPPED, FAILED
- PREVIEWED -> CONFIRMED, MAPPED
- CONFIRMED -> IMPORTED, FAILED
- IMPORTED -> (end)
- FAILED -> UPLOADED

### admissions.admission_application  (field `state`)

- SUBMITTED -> VALIDATED, REJECTED
- VALIDATED -> DUPLICATE_REVIEW, SCREENING, REJECTED
- DUPLICATE_REVIEW -> SCREENING, REJECTED
- SCREENING -> APPROVED, REJECTED
- APPROVED -> ENROLLED
- REJECTED -> SUBMITTED
- ENROLLED -> (end)

### students.student_transfer  (field `state`)

- REQUESTED -> CLEARANCE, REJECTED
- CLEARANCE -> APPROVED, REJECTED
- APPROVED -> COMPLETED
- REJECTED -> (end)
- COMPLETED -> (end)

### students.duplicate_student_suspect  (field `state`)

- OPEN -> CONFIRMED_DUPLICATE, DISMISSED
- CONFIRMED_DUPLICATE -> (end)
- DISMISSED -> (end)

### students.student_suspension  (field `state`)

- PROPOSED -> APPROVED, REVOKED
- APPROVED -> ACTIVE, REVOKED
- ACTIVE -> ENDED, REVOKED
- ENDED -> (end)
- REVOKED -> (end)

### family.student_guardian  (field `state`)

- PENDING -> LINKED, REJECTED
- LINKED -> REMOVED
- REJECTED -> PENDING
- REMOVED -> PENDING

### family.link_request  (field `state`)

- SUBMITTED -> OTP_VERIFIED, MATCHED, NEEDS_SCHOOL_REVIEW, REJECTED
- OTP_VERIFIED -> MATCHED, NEEDS_SCHOOL_REVIEW
- MATCHED -> NEEDS_SCHOOL_REVIEW, APPROVED
- NEEDS_SCHOOL_REVIEW -> APPROVED, REJECTED
- APPROVED -> (end)
- REJECTED -> SUBMITTED

### family.relationship_dispute  (field `state`)

- OPEN -> UNDER_REVIEW
- UNDER_REVIEW -> RESOLVED
- RESOLVED -> (end)

### staff.staff_record  (field `state`)

- PENDING -> ACTIVE, EXITED
- ACTIVE -> ON_LEAVE, SUSPENDED, EXITED
- ON_LEAVE -> ACTIVE, EXITED
- SUSPENDED -> ACTIVE, EXITED
- EXITED -> (end)

### staff.leave_request  (field `state`)

- PENDING -> APPROVED, REJECTED, CANCELLED
- APPROVED -> CANCELLED
- REJECTED -> (end)
- CANCELLED -> (end)

### lessons.lesson  (field `state`)

- PENDING_RECORD -> COMPLETED, CANCELLED, RESCHEDULED
- SCHEDULED -> COMPLETED, CANCELLED, RESCHEDULED
- COMPLETED -> (end)
- CANCELLED -> (end)
- RESCHEDULED -> SCHEDULED, COMPLETED

### lessons.lesson_voice_entry  (field `state`)

- PROPOSED -> CONFIRMED, DISCARDED
- CONFIRMED -> (end)
- DISCARDED -> (end)

### attendance.attendance_session  (field `state`)

- OPEN -> SUBMITTED
- SUBMITTED -> LOCKED, OPEN
- LOCKED -> (end)

### timetable.timetable_version  (field `state`)

- DRAFT -> APPROVED
- APPROVED -> PUBLISHED, DRAFT
- PUBLISHED -> SUPERSEDED
- SUPERSEDED -> (end)

### assignments.assignment  (field `state`)

- DRAFT -> PUBLISHED
- PUBLISHED -> CLOSED
- CLOSED -> PUBLISHED

### assignments.submission  (field `state`)

- NOT_SUBMITTED -> SUBMITTED
- SUBMITTED -> MARKED, RESUBMIT
- MARKED -> RETURNED, SUBMITTED
- RETURNED -> RESUBMIT
- RESUBMIT -> SUBMITTED

### assessment.assessment  (field `state`)

- DRAFT -> OPEN
- OPEN -> SCORES_ENTERED, DRAFT
- SCORES_ENTERED -> CLOSED, OPEN
- CLOSED -> (end)

### assessment.exam_schedule  (field `state`)

- DRAFT -> PUBLISHED
- PUBLISHED -> CLOSED
- CLOSED -> (end)

### assessment.score_import_job  (field `state`)

- PROPOSED -> CONFIRMED, DISCARDED
- CONFIRMED -> (end)
- DISCARDED -> (end)

### results.report_comment  (field `state`)

- DRAFT -> APPROVED
- APPROVED -> DRAFT

### reports.report_card  (field `state`)

- DRAFT -> APPROVED
- APPROVED -> PUBLISHED, DRAFT
- PUBLISHED -> REVISED
- REVISED -> APPROVED

### reports.transcript  (field `state`)

- DRAFT -> ISSUED
- ISSUED -> REVOKED
- REVOKED -> (end)

### reports.certificate  (field `state`)

- ISSUED -> REVOKED
- REVOKED -> (end)

### fees.student_discount  (field `state`)

- PENDING -> APPROVED, REJECTED
- APPROVED -> (end)
- REJECTED -> (end)

### fees.invoice  (field `state`)

- DRAFT -> ISSUED, CANCELLED
- ISSUED -> PARTIAL, PAID, OVERDUE, CANCELLED, WRITTEN_OFF
- PARTIAL -> PAID, OVERDUE, WRITTEN_OFF
- OVERDUE -> PARTIAL, PAID, WRITTEN_OFF
- PAID -> (end)
- CANCELLED -> (end)
- WRITTEN_OFF -> (end)

### fees.payment  (field `state`)

- PENDING -> VERIFIED, FAILED
- VERIFIED -> REVERSED
- FAILED -> (end)
- REVERSED -> (end)

### fees.refund  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> PAID
- REJECTED -> (end)
- PAID -> (end)

### fees.write_off  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> (end)
- REJECTED -> (end)

### fees.payment_dispute  (field `state`)

- OPEN -> INVESTIGATING, REJECTED
- INVESTIGATING -> RESOLVED, REJECTED
- RESOLVED -> (end)
- REJECTED -> (end)

### sales.sale  (field `state`)

- OPEN -> COMPLETED, VOID
- COMPLETED -> RETURNED
- RETURNED -> (end)
- VOID -> (end)

### sales.sale_return  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> REFUNDED
- REJECTED -> (end)
- REFUNDED -> (end)

### sales.cash_up  (field `state`)

- OPEN -> SUBMITTED
- SUBMITTED -> APPROVED, OPEN
- APPROVED -> (end)

### inventory.stock_transfer  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> IN_TRANSIT
- IN_TRANSIT -> RECEIVED
- RECEIVED -> (end)
- REJECTED -> (end)

### inventory.stock_count  (field `state`)

- OPEN -> SUBMITTED
- SUBMITTED -> APPROVED, OPEN
- APPROVED -> (end)

### inventory.purchase_request  (field `state`)

- DRAFT -> SUBMITTED
- SUBMITTED -> APPROVED, REJECTED
- APPROVED -> ORDERED
- ORDERED -> RECEIVED
- RECEIVED -> (end)
- REJECTED -> DRAFT

### payroll.pay_run  (field `state`)

- DRAFT -> CALCULATING
- CALCULATING -> UNDER_REVIEW, DRAFT
- UNDER_REVIEW -> APPROVED, DRAFT
- APPROVED -> PROCESSED, UNDER_REVIEW
- PROCESSED -> PAID
- PAID -> LOCKED
- LOCKED -> (end)

### payroll.salary_advance  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> REPAYING
- REPAYING -> CLEARED
- CLEARED -> (end)
- REJECTED -> (end)

### payroll.payroll_adjustment  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> (end)
- REJECTED -> (end)

### communication.announcement  (field `state`)

- DRAFT -> SCHEDULED, SENT
- SCHEDULED -> SENT, DRAFT
- SENT -> EXPIRED
- EXPIRED -> (end)

### communication.request  (field `state`)

- SUBMITTED -> RECEIVED
- RECEIVED -> UNDER_REVIEW
- UNDER_REVIEW -> NEEDS_INFORMATION, APPROVED, REJECTED, COMPLETED
- NEEDS_INFORMATION -> UNDER_REVIEW
- APPROVED -> COMPLETED
- REJECTED -> (end)
- COMPLETED -> (end)

### communication.appointment  (field `state`)

- REQUESTED -> APPROVED, REJECTED, CANCELLED
- APPROVED -> COMPLETED, CANCELLED
- REJECTED -> (end)
- COMPLETED -> (end)
- CANCELLED -> (end)

### communication.emergency_alert  (field `state`)

- DRAFT -> SENT
- SENT -> (end)

### documents.document  (field `state`)

- PENDING -> VERIFIED, REJECTED, NEEDS_UPDATE
- VERIFIED -> EXPIRED, NEEDS_UPDATE, ARCHIVED_DOC
- REJECTED -> PENDING
- EXPIRED -> PENDING, ARCHIVED_DOC
- NEEDS_UPDATE -> PENDING
- ARCHIVED_DOC -> (end)

### documents.digital_form  (field `state`)

- DRAFT -> PUBLISHED
- PUBLISHED -> CLOSED
- CLOSED -> PUBLISHED

### transport.trip  (field `state`)

- SCHEDULED -> STARTED, CANCELLED
- STARTED -> IN_TRANSIT, DELAYED, CANCELLED
- IN_TRANSIT -> COMPLETED, DELAYED
- DELAYED -> IN_TRANSIT, COMPLETED, CANCELLED
- COMPLETED -> (end)
- CANCELLED -> (end)

### health.medical_consent  (field `state`)

- REQUESTED -> GIVEN, DECLINED
- GIVEN -> WITHDRAWN
- DECLINED -> GIVEN
- WITHDRAWN -> GIVEN

### health.health_incident  (field `state`)

- REPORTED -> ATTENDED
- ATTENDED -> PARENT_NOTIFIED, CLOSED
- PARENT_NOTIFIED -> CLOSED
- CLOSED -> (end)

### library.loan  (field `state`)

- ISSUED -> RETURNED, OVERDUE, LOST
- OVERDUE -> RETURNED, LOST
- RETURNED -> (end)
- LOST -> (end)

### library.reservation  (field `state`)

- WAITING -> READY, CANCELLED
- READY -> FULFILLED, CANCELLED
- FULFILLED -> (end)
- CANCELLED -> (end)

### library.fine  (field `state`)

- UNPAID -> PAID, WAIVED
- PAID -> (end)
- WAIVED -> (end)

### assets.asset_transfer  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> COMPLETED
- REJECTED -> (end)
- COMPLETED -> (end)

### assets.maintenance_request  (field `state`)

- REPORTED -> APPROVED, REJECTED
- APPROVED -> IN_PROGRESS
- IN_PROGRESS -> COMPLETED
- COMPLETED -> (end)
- REJECTED -> (end)

### assets.asset_disposal  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> DISPOSED
- REJECTED -> (end)
- DISPOSED -> (end)

### events.event  (field `state`)

- DRAFT -> PENDING_APPROVAL, CANCELLED
- PENDING_APPROVAL -> APPROVED, DRAFT
- APPROVED -> OPEN, CANCELLED
- OPEN -> ONGOING, CANCELLED
- ONGOING -> COMPLETED
- COMPLETED -> (end)
- CANCELLED -> (end)

### discipline.case  (field `state`)

- REPORTED -> RECEIVED
- RECEIVED -> UNDER_REVIEW
- UNDER_REVIEW -> FACTS_RECORDED
- FACTS_RECORDED -> ACTION, SUPPORT_PLAN, RESOLVED
- ACTION -> FOLLOW_UP, RESOLVED
- SUPPORT_PLAN -> FOLLOW_UP, RESOLVED
- FOLLOW_UP -> RESOLVED
- RESOLVED -> CLOSED, FOLLOW_UP
- CLOSED -> (end)

### discipline.case_action  (field `state`)

- PROPOSED -> APPROVED, CANCELLED
- APPROVED -> DONE, CANCELLED
- DONE -> (end)
- CANCELLED -> (end)

### discipline.appeal  (field `state`)

- SUBMITTED -> UNDER_REVIEW
- UNDER_REVIEW -> UPHELD, DISMISSED
- UPHELD -> (end)
- DISMISSED -> (end)

### lms.course  (field `state`)

- DRAFT -> PUBLISHED
- PUBLISHED -> ARCHIVED_COURSE, DRAFT
- ARCHIVED_COURSE -> (end)

### lms.quiz  (field `state`)

- DRAFT -> PUBLISHED
- PUBLISHED -> CLOSED
- CLOSED -> (end)

### community.proposal  (field `state`)

- DRAFT -> OPEN
- OPEN -> VOTING, ARCHIVED_P
- VOTING -> APPROVED, REJECTED
- APPROVED -> ARCHIVED_P
- REJECTED -> ARCHIVED_P
- ARCHIVED_P -> (end)

### community.pta_meeting  (field `state`)

- PLANNED -> HELD, CANCELLED
- HELD -> MINUTES_PUBLISHED
- MINUTES_PUBLISHED -> (end)
- CANCELLED -> (end)

### command_center.task  (field `state`)

- OPEN -> DONE, CANCELLED
- DONE -> OPEN
- CANCELLED -> (end)

### command_center.alert  (field `state`)

- OPEN -> ACKNOWLEDGED, RESOLVED
- ACKNOWLEDGED -> RESOLVED
- RESOLVED -> (end)

### command_center.approval_request  (field `state`)

- PENDING -> APPROVED, REJECTED, RETURNED
- APPROVED -> (end)
- REJECTED -> (end)
- RETURNED -> PENDING

### command_center.exception_item  (field `state`)

- OPEN -> RESOLVED, IGNORED
- RESOLVED -> (end)
- IGNORED -> OPEN

### security.data_export_request  (field `state`)

- REQUESTED -> APPROVED, REJECTED
- APPROVED -> READY
- READY -> (end)
- REJECTED -> (end)

### results.result_sheet (hand-written)

- DRAFT -> SCORES_ENTERING, CALCULATED
- SCORES_ENTERING -> CALCULATED
- CALCULATED -> SCORES_ENTERING, VALIDATION_PENDING, SUBMITTED
- VALIDATION_PENDING -> SCORES_ENTERING, SUBMITTED
- SUBMITTED -> UNDER_REVIEW, SCORES_ENTERING
- UNDER_REVIEW -> APPROVED, SCORES_ENTERING
- APPROVED -> LOCKED, UNDER_REVIEW
- LOCKED -> PUBLISHED
- PUBLISHED -> (end)

### results.correction: REQUESTED -> APPROVED -> APPLIED | REJECTED (requester cannot approve own request)
### school_application: DRAFT -> PENDING -> NEEDS_INFO <-> PENDING -> APPROVED | REJECTED
### membership/portal access: ACTIVE -> RESTRICTED -> SUSPENDED -> ARCHIVED (restore returns to ACTIVE, history kept)
