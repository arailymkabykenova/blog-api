from celery import shared_task
from django.core.mail import send_mail

from apps.blog.models import Comment

NEW_COMMENT_SUBJECT='New comment on "{title}"'
NEW_COMMENT_MESSAGE="{first_name} {last_name} wrote a comment:\n\n{body}"

@shared_task
def send_new_comment_email(comment_id:int)->None:
    """Send an email to the author of the post about a new comm"""
    comment:Comment|None=(Comment.objects.select_related("author","post__author")).filter(pk=comment_id).first()

    if comment is None or comment.author_id==comment.post.author_id:
        return


    send_mail(
        subject=NEW_COMMENT_SUBJECT.format(title=comment.post.title),
        message=NEW_COMMENT_MESSAGE.format(
            first_name=comment.author.first_name,
            last_name=comment.author.last_name,
            body=comment.body
        ),
        from_email=None,
        recipient_list=[comment.post.author.email],
    )