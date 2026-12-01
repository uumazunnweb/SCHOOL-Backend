from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, forbidden, not_found
from m02_memberships.views import SchoolView

from .models import Community, CommunityMember, Post, Proposal, Vote


class Join(SchoolView):
    """Rules must be accepted before joining. Membership is automatic only where the school relationship exists."""
    perm = {"POST": "community.community_member.create"}

    def post(self, request, school_id, pk):
        c = Community.objects.filter(pk=pk).first()
        if not c:
            raise not_found()
        if c.rules and not request.data.get("rules_accepted"):
            return Response({"rules": c.rules, "needs_acceptance": True}, status=200)
        m, _ = CommunityMember.objects.get_or_create(school=request.school, community=c, account=request.user, defaults={"rules_accepted": True, "created_by": request.user})
        return Response({"joined": True, "member_state": m.member_state})


class PostOfficial(SchoolView):
    """Only the school (officers/moderators/admin) can post OFFICIAL announcements."""
    perm = {"POST": "community.post.create"}

    def post(self, request, school_id):
        c = Community.objects.filter(pk=request.data.get("community")).first()
        if not c:
            raise not_found()
        mem = CommunityMember.objects.filter(community=c, account=request.user, member_state="ACTIVE").first()
        kind = request.data.get("kind", "POST")
        if not mem:
            raise forbidden("Join the community first.")
        if kind == "OFFICIAL" and mem.role not in ("OFFICER", "ADMIN", "MODERATOR"):
            raise forbidden("Only school officers can post official announcements.")
        p = Post.objects.create(school=request.school, community=c, author=request.user, kind=kind, body=request.data.get("body", ""), created_by=request.user)
        return Response({"id": str(p.pk)}, status=201)


class Moderate(SchoolView):
    perm = {"POST": "community.post.update"}

    def post(self, request, school_id, pk):
        from .models import ModerationAction
        p = Post.objects.filter(pk=pk).first()
        if not p or not request.data.get("reason"):
            raise ApiError("validation_error", "reason is required.")
        p.visibility = "HIDDEN" if request.data.get("action") == "hide" else "VISIBLE"
        p.save()
        ModerationAction.objects.create(school=request.school, post=p, community=p.community, moderator=request.user, action=request.data.get("action", "hide"), reason=request.data["reason"], created_by=request.user)
        audit("community.moderated", actor=request.user, school=request.school, obj=p, reason=request.data["reason"])
        return Response({"visibility": p.visibility})


class CastVote(SchoolView):
    """Eligibility + one vote per member + deadline + audit. AI can never vote."""
    perm = {"POST": "community.vote.create"}

    def post(self, request, school_id, pk):
        pr = Proposal.objects.filter(pk=pk).first()
        if not pr or pr.state != "VOTING":
            raise ApiError("conflict", "Voting is not open.", 409)
        if pr.voting_ends_at and pr.voting_ends_at < timezone.now():
            raise ApiError("conflict", "Voting has ended.", 409)
        mem = CommunityMember.objects.filter(community=pr.community, account=request.user, member_state="ACTIVE").first()
        elig = pr.eligibility or {}
        if not mem or (elig.get("roles") and mem.role not in elig["roles"]):
            raise forbidden("You are not eligible to vote on this proposal.")
        if Vote.objects.filter(proposal=pr, account=request.user).exists():
            raise ApiError("conflict", "You have already voted.", 409)
        v = Vote.objects.create(school=request.school, proposal=pr, account=request.user, choice=request.data.get("choice", "ABSTAIN"), created_by=request.user)
        audit("proposal.voted", actor=request.user, school=request.school, obj=pr, after={"voted": True})
        return Response({"recorded": True}, status=201)


class Tally(SchoolView):
    perm = {"GET": "community.proposal.view"}

    def get(self, request, school_id, pk):
        pr = Proposal.objects.filter(pk=pk).first()
        if not pr:
            raise not_found()
        from django.db.models import Count
        t = dict(Vote.objects.filter(proposal=pr).values_list("choice").annotate(c=Count("id")))
        return Response({"state": pr.state, "yes": t.get("YES", 0), "no": t.get("NO", 0), "abstain": t.get("ABSTAIN", 0), "total": sum(t.values())})


school_urlpatterns = [path("community/communities/<uuid:pk>/join", Join.as_view()), path("community/posts/create", PostOfficial.as_view()),
                      path("community/posts/<uuid:pk>/moderate", Moderate.as_view()), path("community/proposals/<uuid:pk>/vote", CastVote.as_view()),
                      path("community/proposals/<uuid:pk>/tally", Tally.as_view())]
urlpatterns = []
