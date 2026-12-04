"""Deletes a set's video file when the set is deleted, after commit.

``post_delete`` runs for direct deletes, queryset deletes, and cascades (a
removed exercise row, a finished, discarded, or deleted workout, a deleted
account), so every path is covered. Database-level cascades would skip it,
which is why the project never uses them.
"""

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import SessionSet
from .services import delete_video_file_on_commit


@receiver(post_delete, sender=SessionSet)
def delete_set_video(sender, instance, **kwargs):
    delete_video_file_on_commit(instance.video.name)
