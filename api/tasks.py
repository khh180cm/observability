import time
import random
import logging
from celery import shared_task
from opentelemetry import trace
import redis
from django.conf import settings

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


@shared_task(bind=True)
def process_order(self, order_id, user_id):
    """
    Simulates order processing with multiple steps.
    This task demonstrates distributed tracing across async jobs.
    """
    with tracer.start_as_current_span("process_order") as span:
        span.set_attribute("order.id", order_id)
        span.set_attribute("user.id", user_id)

        logger.info(f"Processing order {order_id} for user {user_id}")

        # Step 1: Validate order
        validate_order(order_id)

        # Step 2: Check inventory
        inventory_status = check_inventory(order_id)

        # Step 3: Process payment
        payment_result = process_payment(order_id, user_id)

        # Step 4: Update cache
        update_order_cache(order_id, "completed")

        logger.info(f"Order {order_id} completed successfully")

        return {
            "order_id": order_id,
            "status": "completed",
            "inventory_status": inventory_status,
            "payment_result": payment_result
        }


def validate_order(order_id):
    """Validate order details"""
    with tracer.start_as_current_span("validate_order") as span:
        span.set_attribute("order.id", order_id)
        time.sleep(random.uniform(0.1, 0.3))
        logger.info(f"Order {order_id} validated")
        return True


def check_inventory(order_id):
    """Check inventory availability"""
    with tracer.start_as_current_span("check_inventory") as span:
        span.set_attribute("order.id", order_id)
        time.sleep(random.uniform(0.2, 0.5))

        # Simulate occasional inventory issues
        if random.random() < 0.1:
            logger.warning(f"Low inventory for order {order_id}")
            span.set_attribute("inventory.status", "low")
            return "low"

        logger.info(f"Inventory checked for order {order_id}")
        span.set_attribute("inventory.status", "available")
        return "available"


def process_payment(order_id, user_id):
    """Process payment for order"""
    with tracer.start_as_current_span("process_payment") as span:
        span.set_attribute("order.id", order_id)
        span.set_attribute("user.id", user_id)

        time.sleep(random.uniform(0.3, 0.7))

        # Simulate occasional payment failures
        if random.random() < 0.05:
            logger.error(f"Payment failed for order {order_id}")
            span.set_attribute("payment.status", "failed")
            span.set_attribute("error", True)
            raise Exception(f"Payment processing failed for order {order_id}")

        logger.info(f"Payment processed for order {order_id}")
        span.set_attribute("payment.status", "success")
        return "success"


def update_order_cache(order_id, status):
    """Update order status in Redis cache"""
    with tracer.start_as_current_span("update_order_cache") as span:
        span.set_attribute("order.id", order_id)
        span.set_attribute("cache.status", status)

        try:
            # Connect to Redis
            r = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=0,
                decode_responses=True
            )

            # Store order status
            cache_key = f"order:{order_id}:status"
            r.setex(cache_key, 3600, status)  # Expire in 1 hour

            logger.info(f"Order {order_id} status updated in cache: {status}")
            span.set_attribute("cache.operation", "success")

        except Exception as e:
            logger.error(f"Failed to update cache for order {order_id}: {e}")
            span.set_attribute("cache.operation", "failed")
            span.set_attribute("error", True)
            # Don't raise - cache failure shouldn't fail the whole operation


@shared_task
def cleanup_old_orders():
    """
    Cleanup task that runs periodically.
    Demonstrates scheduled task tracing.
    """
    with tracer.start_as_current_span("cleanup_old_orders") as span:
        logger.info("Starting cleanup of old orders")

        # Simulate cleanup work
        time.sleep(random.uniform(1.0, 2.0))

        cleaned_count = random.randint(10, 50)
        span.set_attribute("orders.cleaned", cleaned_count)

        logger.info(f"Cleaned up {cleaned_count} old orders")

        return {"cleaned_count": cleaned_count}


@shared_task
def generate_metrics_report(metric_type="daily"):
    """
    Generate metrics report.
    Demonstrates complex async processing with multiple spans.
    """
    with tracer.start_as_current_span("generate_metrics_report") as span:
        span.set_attribute("report.type", metric_type)

        logger.info(f"Generating {metric_type} metrics report")

        # Collect metrics from different sources
        with tracer.start_as_current_span("collect_api_metrics"):
            time.sleep(random.uniform(0.2, 0.4))
            api_metrics = {"requests": random.randint(1000, 5000)}

        with tracer.start_as_current_span("collect_user_metrics"):
            time.sleep(random.uniform(0.2, 0.4))
            user_metrics = {"active_users": random.randint(100, 500)}

        with tracer.start_as_current_span("collect_order_metrics"):
            time.sleep(random.uniform(0.2, 0.4))
            order_metrics = {"orders": random.randint(50, 200)}

        # Aggregate results
        with tracer.start_as_current_span("aggregate_metrics"):
            time.sleep(random.uniform(0.1, 0.2))

            report = {
                "type": metric_type,
                "api": api_metrics,
                "users": user_metrics,
                "orders": order_metrics,
                "timestamp": time.time()
            }

        logger.info(f"Metrics report generated: {report}")

        return report
