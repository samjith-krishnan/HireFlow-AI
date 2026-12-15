
from celery import shared_task

from apps.applications.models import Application
from apps.ai.services import ResumeParserService


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def process_application_resume(self, application_id):

    try:
        application = Application.objects.get(
            id=application_id
        )

        ResumeParserService.process_application(
            application
        )

        return {
            "application_id": str(application.id),
            "status": "processed",
            "ai_score": float(application.ai_score)
            if application.ai_score is not None
            else None,
        }

    except Application.DoesNotExist:
        return {
            "application_id": str(application_id),
            "status": "application_not_found",
        }

    except Exception as exc:
        raise self.retry(exc=exc)
