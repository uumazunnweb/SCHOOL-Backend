# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.SalaryStructure, resource='payroll.salary_structure', slug='payroll/salary-structures', label='SalaryStructure',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.StaffSalary, resource='payroll.staff_salary', slug='payroll/staff-salaries', label='StaffSalary',
        search_fields=[], filter_fields=['staff'],
        sensitive={'basic_kobo': 'payroll.salary.view', 'allowances': 'payroll.salary.view', 'deductions': 'payroll.salary.view', 'account_no': 'payroll.salary.view', 'bank_name': 'payroll.salary.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.PayRun, resource='payroll.pay_run', slug='payroll/pay-runs', label='PayRun',
        search_fields=[], filter_fields=['state', 'period'],
        sensitive={'gross_kobo': 'payroll.salary.view', 'net_kobo': 'payroll.salary.view', 'deductions_kobo': 'payroll.salary.view'}, workflow={'DRAFT': ['CALCULATING'], 'CALCULATING': ['UNDER_REVIEW', 'DRAFT'], 'UNDER_REVIEW': ['APPROVED', 'DRAFT'], 'APPROVED': ['PROCESSED', 'UNDER_REVIEW'], 'PROCESSED': ['PAID'], 'PAID': ['LOCKED'], 'LOCKED': []}, workflow_field='state',
        actions={'review': {'to': 'UNDER_REVIEW', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'process': {'to': 'PROCESSED', 'perm': 'approve'}, 'mark_paid': {'to': 'PAID', 'perm': 'approve'}, 'lock': {'to': 'LOCKED', 'perm': 'approve'}}, tabs={'lines': {'model': 'm24_payroll.PayRunLine', 'fk': 'run'}}, stats={'paid': {'state': 'PAID'}, 'pending': {'state': 'UNDER_REVIEW'}}, sync=False,
        scope_field='created_by', title_field='period', sensitive_read=False),
    ModelSpec(
        model=m.PayRunLine, resource='payroll.pay_run_line', slug='payroll/pay-run-lines', label='PayRunLine',
        search_fields=[], filter_fields=[],
        sensitive={'gross_kobo': 'payroll.salary.view', 'net_kobo': 'payroll.salary.view', 'deductions_kobo': 'payroll.salary.view', 'previous_net_kobo': 'payroll.salary.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='run', sensitive_read=False),
    ModelSpec(
        model=m.Payslip, resource='payroll.payslip', slug='payroll/payslips', label='Payslip',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='staff__account', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.SalaryAdvance, resource='payroll.salary_advance', slug='payroll/salary-advances', label='SalaryAdvance',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['REPAYING'], 'REPAYING': ['CLEARED'], 'CLEARED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.PayrollAdjustment, resource='payroll.payroll_adjustment', slug='payroll/payroll-adjustments', label='PayrollAdjustment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='run', sensitive_read=False),
    ModelSpec(
        model=m.OvertimeRecord, resource='payroll.overtime_record', slug='payroll/overtime-records', label='OvertimeRecord',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
]
