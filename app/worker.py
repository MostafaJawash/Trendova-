"""Email worker: ack only after SMTP success, retry with delayed queues, then DLQ."""
import json
import logging
import smtplib
import time
import socket
import threading
from email.message import EmailMessage
import pika
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.database import SessionLocal
import app.core.model_registry  # register relationship targets for the standalone worker
from app.core.queue import EXCHANGE, DLX, QUEUE, declare
from app.modules.orders.models import SentEmail
from prometheus_client import start_http_server
from app.core.logging_json import configure_logging, correlation_id, log_extra
from app.core.observability import EMAILS, DLQ, WORKER_PROCESSING, WORKER_RETRIES, INSTANCE

configure_logging('worker')
log = logging.getLogger(__name__)
WORKER_HOSTNAME = socket.gethostname()

def send_email(payload):
    message = EmailMessage(); message['From'] = settings.smtp_from; message['To'] = payload['recipient']; message['Subject'] = f"Order #{payload['order']['id']} {payload['kind']}"
    order = payload['order']; items = '\n'.join(f"- {x['product_name']} x{x['quantity']}: {x['subtotal']}" for x in order['items'])
    message.set_content(f"Order #{order['id']} is {order['status']}.\nTotal: {order['total_amount']}\nItems:\n{items}")
    client=smtplib.SMTP_SSL if settings.smtp_ssl else smtplib.SMTP
    with client(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout_seconds) as smtp:
        if settings.smtp_starttls: smtp.starttls()
        if settings.smtp_user: smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)

def already_sent(payload):
    if not settings.worker_idempotency:
        return False
    db = SessionLocal()
    try:
        marker = SentEmail(order_id=payload['order']['id'], kind=payload['kind']); db.add(marker); db.commit(); return False
    except IntegrityError:
        db.rollback(); return True
    finally: db.close()

def callback(channel, method, properties, body):
    payload = json.loads(body)
    cid=(getattr(properties,'headers',None) or {}).get('x-correlation-id') or payload.get('correlation_id','')
    token=correlation_id.set(cid); started=time.perf_counter(); result='failed'
    WORKER_RETRIES.labels(INSTANCE).set(int(payload.get('attempt',0)))
    log.info('Message consumed',extra=log_extra('message_consumed',queue=QUEUE,attempt=payload.get('attempt',0),order_id=payload.get('order',{}).get('id')))
    if already_sent(payload):
        log.info('Duplicate email ignored',extra=log_extra('email_duplicate',order_id=payload['order']['id'])); channel.basic_ack(method.delivery_tag);correlation_id.reset(token); return
    try:
        send_email(payload);result='sent';EMAILS.labels('sent',INSTANCE).inc();log.info('Email sent',extra=log_extra('email_sent',order_id=payload['order']['id'],recipient=payload['recipient']));channel.basic_ack(method.delivery_tag)
    except Exception:
        EMAILS.labels('failed',INSTANCE).inc()
        # Marker is removed so another delivery may make the actual send attempt.
        if settings.worker_idempotency:
            db = SessionLocal(); db.query(SentEmail).filter_by(order_id=payload['order']['id'], kind=payload['kind']).delete(); db.commit(); db.close()
        attempt = int(payload.get('attempt', 0)) + 1
        if attempt >= 3:
            DLQ.labels(INSTANCE).inc();channel.basic_publish(DLX, 'dead', body, properties=pika.BasicProperties(delivery_mode=2,headers={'x-correlation-id':cid}));log.exception('Email moved to DLQ',extra=log_extra('message_dlq',queue='email.dead',attempt=attempt))
        else:
            payload['attempt'] = attempt
            channel.basic_publish('', f'email.retry.{attempt}', json.dumps(payload).encode(), properties=pika.BasicProperties(delivery_mode=2,headers={'x-correlation-id':cid}));log.exception('Email failed; scheduled retry',extra=log_extra('email_retry',queue=f'email.retry.{attempt}',attempt=attempt))
        channel.basic_ack(method.delivery_tag)
    finally:
        WORKER_PROCESSING.labels(result,INSTANCE).observe(time.perf_counter()-started);correlation_id.reset(token)

def main():
    start_http_server(9100)
    while True:
        try:
            connection = pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url)); channel = connection.channel(); declare(channel); channel.basic_qos(prefetch_count=1); channel.basic_consume(QUEUE, callback, auto_ack=False)
            log.info('Email worker consuming worker=%s queue=%s', WORKER_HOSTNAME, QUEUE); channel.start_consuming()
        except Exception:
            log.exception('RabbitMQ connection/consumer failed; retrying in 2 seconds')
            time.sleep(2)
if __name__ == '__main__': main()
