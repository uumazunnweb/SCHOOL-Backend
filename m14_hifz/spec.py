# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.HifzTarget, resource='hifz.hifz_target', slug='hifz/hifz-targets', label='HifzTarget',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.HifzSession, resource='hifz.hifz_session', slug='hifz/hifz-sessions', label='HifzSession',
        search_fields=[], filter_fields=['date', 'teacher', 'group'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'records': {'model': 'm14_hifz.HifzRecord', 'fk': 'session'}}, stats={}, sync=True,
        scope_field='created_by', title_field='date', sensitive_read=False),
    ModelSpec(
        model=m.HifzRecord, resource='hifz.hifz_record', slug='hifz/hifz-records', label='HifzRecord',
        search_fields=['surah', 'notes'], filter_fields=['student', 'session', 'teacher', 'date', 'kind', 'outcome'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={'passed': {'outcome': 'PASSED'}, 'revision': {'kind': 'REVISION'}, 'new_memorization': {'kind': 'NEW'}}, sync=True,
        scope_field='student__account', title_field='surah', sensitive_read=False),
    ModelSpec(
        model=m.HifzProgress, resource='hifz.hifz_progress', slug='hifz/hifz-progresses', label='HifzProgress',
        search_fields=[], filter_fields=['student'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.HifzReview, resource='hifz.hifz_review', slug='hifz/hifz-reviews', label='HifzReview',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='record', sensitive_read=False),
    ModelSpec(
        model=m.KhatmahRecord, resource='hifz.khatmah_record', slug='hifz/khatmah-records', label='KhatmahRecord',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
]
