import pika
import json
import requests
import os
import time
import logging
from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RABBITMQ_URL = os.environ.get('RABBITMQ_URL', 'amqp://admin:ryad@rabbitmq:5672/')
API_SERVICE_URL = os.environ.get('API_SERVICE_URL', 'http://api-service:8002')

# Import inference — model loads here
from inference import predict


def get_image_from_api(image_path: str) -> Image.Image:
    """
    Fetches the image file from the API service media storage.
    """
    url = f"{API_SERVICE_URL}/media/{image_path}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    from io import BytesIO
    return Image.open(BytesIO(resp.content))


def post_result(diagnosis_id: int, disease: str, confidence: float, error: str = None):
    """
    Posts the result back to the API service.
    """
    payload = {
        'diagnosis_id': diagnosis_id,
        'disease': disease,
        'confidence': confidence,
        'error': error,
    }
    try:
        requests.post(
            f"{API_SERVICE_URL}/api/diagnoses/result/",
            json=payload,
            timeout=10
        )
        logger.info(f"Posted result for diagnosis {diagnosis_id}: {disease}")
    except Exception as e:
        logger.error(f"Failed to post result: {e}")


def process_message(ch, method, properties, body):
    """
    Called for each message consumed from diagnosis_jobs queue.
    """
    try:
        data = json.loads(body)
        diagnosis_id = data['diagnosis_id']
        image_path = data['image_path']

        logger.info(f"Processing diagnosis {diagnosis_id}, image: {image_path}")

        image = get_image_from_api(image_path)
        result = predict(image)

        post_result(
            diagnosis_id=diagnosis_id,
            disease=result['disease'],
            confidence=result['confidence'],
        )

        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        logger.error(f"Error processing message: {e}")
        post_result(
            diagnosis_id=data.get('diagnosis_id'),
            disease=None,
            confidence=None,
            error=str(e),
        )
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_worker():
    """
    Connects to RabbitMQ and starts consuming.
    Retries on connection failure.
    """
    while True:
        try:
            logger.info("[dl-worker] Connecting to RabbitMQ...")
            params = pika.URLParameters(RABBITMQ_URL)
            connection = pika.BlockingConnection(params)
            channel = connection.channel()

            channel.queue_declare(queue='diagnosis_jobs', durable=True)
            channel.basic_qos(prefetch_count=1)  # one job at a time
            channel.basic_consume(
                queue='diagnosis_jobs',
                on_message_callback=process_message,
            )

            logger.info("[dl-worker] Waiting for diagnosis jobs...")
            channel.start_consuming()

        except pika.exceptions.AMQPConnectionError:
            logger.warning("[dl-worker] RabbitMQ not available, retrying in 5s...")
            time.sleep(5)
        except KeyboardInterrupt:
            logger.info("[dl-worker] Shutting down.")
            break


if __name__ == '__main__':
    start_worker()