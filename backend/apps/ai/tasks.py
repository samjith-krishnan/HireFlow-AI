
from celery import shared_task

from apps.applications.models import Application
from apps.common.choices import AIProcessingStatus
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

        # Mark as processing
        application.ai_processing_status = (
            AIProcessingStatus.PROCESSING
        )
        application.save(
            update_fields=["ai_processing_status"]
        )

        # Process resume and calculate AI score
        ResumeParserService.process_application(
            application
        )

        # Mark as completed
        application.ai_processing_status = (
            AIProcessingStatus.COMPLETED
        )
        application.save(
            update_fields=["ai_processing_status"]
        )

        return {
            "application_id": str(application.id),
            "status": AIProcessingStatus.COMPLETED,
            "ai_score": (
                float(application.ai_score)
                if application.ai_score is not None
                else None
            ),
        }

    except Application.DoesNotExist:
        return {
            "application_id": str(application_id),
            "status": "application_not_found",
        }

    except Exception as exc:

        try:
            application = Application.objects.get(
                id=application_id
            )
            application.ai_processing_status = (
                AIProcessingStatus.FAILED
            )
            application.save(
                update_fields=["ai_processing_status"]
            )
        except Application.DoesNotExist:
            pass

        raise self.retry(exc=exc)
