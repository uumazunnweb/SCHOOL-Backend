# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Community, resource='community.community', slug='community/communities', label='Community',
        search_fields=['name'], filter_fields=['kind'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'members': {'model': 'm34_community.CommunityMember', 'fk': 'community'}, 'posts': {'model': 'm34_community.Post', 'fk': 'community'}, 'meetings': {'model': 'm34_community.PtaMeeting', 'fk': 'community'}, 'projects': {'model': 'm34_community.Project', 'fk': 'community'}, 'knowledge': {'model': 'm34_community.KnowledgeArticle', 'fk': 'community'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.CommunityMember, resource='community.community_member', slug='community/community-members', label='CommunityMember',
        search_fields=[], filter_fields=['community', 'account'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='account', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.Post, resource='community.post', slug='community/posts', label='Post',
        search_fields=['body'], filter_fields=['community', 'kind', 'visibility'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='author', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.PostComment, resource='community.post_comment', slug='community/post-comments', label='PostComment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='post', sensitive_read=False),
    ModelSpec(
        model=m.Poll, resource='community.poll', slug='community/polls', label='Poll',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='post', sensitive_read=False),
    ModelSpec(
        model=m.PollVote, resource='community.poll_vote', slug='community/poll-votes', label='PollVote',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='poll', sensitive_read=False),
    ModelSpec(
        model=m.Proposal, resource='community.proposal', slug='community/proposals', label='Proposal',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['OPEN'], 'OPEN': ['VOTING', 'ARCHIVED_P'], 'VOTING': ['APPROVED', 'REJECTED'], 'APPROVED': ['ARCHIVED_P'], 'REJECTED': ['ARCHIVED_P'], 'ARCHIVED_P': []}, workflow_field='state',
        actions={'open': {'to': 'OPEN', 'perm': 'update'}, 'start_voting': {'to': 'VOTING', 'perm': 'approve'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={'votes': {'model': 'm34_community.Vote', 'fk': 'proposal'}}, stats={}, sync=False,
        scope_field='created_by', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.Vote, resource='community.vote', slug='community/votes', label='Vote',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='account', title_field='proposal', sensitive_read=False),
    ModelSpec(
        model=m.PtaMeeting, resource='community.pta_meeting', slug='community/pta-meetings', label='PtaMeeting',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'PLANNED': ['HELD', 'CANCELLED'], 'HELD': ['MINUTES_PUBLISHED'], 'MINUTES_PUBLISHED': [], 'CANCELLED': []}, workflow_field='state',
        actions={}, tabs={'actions': {'model': 'm34_community.ActionItem', 'fk': 'meeting'}}, stats={}, sync=False,
        scope_field='created_by', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.ActionItem, resource='community.action_item', slug='community/action-items', label='ActionItem',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='meeting', sensitive_read=False),
    ModelSpec(
        model=m.Project, resource='community.project', slug='community/projects', label='Project',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'contributions': {'model': 'm34_community.Contribution', 'fk': 'project'}}, stats={}, sync=False,
        scope_field='created_by', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.Contribution, resource='community.contribution', slug='community/contributions', label='Contribution',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='project', sensitive_read=False),
    ModelSpec(
        model=m.ModerationAction, resource='community.moderation_action', slug='community/moderation-actions', label='ModerationAction',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='post', sensitive_read=False),
    ModelSpec(
        model=m.Survey, resource='community.survey', slug='community/surveys', label='Survey',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.KnowledgeArticle, resource='community.knowledge_article', slug='community/knowledge-articles', label='KnowledgeArticle',
        search_fields=['title', 'body'], filter_fields=['community', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='community', sensitive_read=False),
    ModelSpec(
        model=m.ContentReport, resource='community.content_report', slug='community/content-reports', label='ContentReport',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='post', sensitive_read=False),
]
