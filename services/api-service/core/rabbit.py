import pika
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def publish_diagnosis_job(diagnosis_id, image_path):
    """
    Publishes a job to RabbitMQ so the DL service can process it.
    """
    try:
        params = pika.URLParameters(settings.RABBITMQ_URL)
        connection = pika.BlockingConnection(params)
        channel = connection.channel()

        channel.queue_declare(queue='diagnosis_jobs', durable=True)

        message = json.dumps({
            'diagnosis_id': diagnosis_id,
            'image_path': image_path,
        })

        channel.basic_publish(
            exchange='',
            routing_key='diagnosis_jobs',
            body=message,
            properties=pika.BasicProperties(
                delivery_mode=2,    # make message persistent
            )
        )

        connection.close()
        logger.info(f"Published diagnosis job {diagnosis_id} to RabbitMQ")
        return True

    except Exception as e:
        logger.error(f"Failed to publish to RabbitMQ: {e}")
        return False