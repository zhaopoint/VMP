"""Celery 异步任务配置"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "vmp",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    task_queues={
        "default": {},      # 默认队列
        "feishu": {},       # 飞书消息推送队列
        "scanner": {},      # 扫描器同步队列
    },
    # Beat 定时调度（直接内联定义，避免与 scanner_tasks 循环导入）
    beat_schedule={
        # 扫描器增量同步：每 15 分钟
        "sync-all-scanners-every-15min": {
            "task": "scanner.sync_all",
            "schedule": 900.0,
            "options": {"queue": "scanner"},
        },
    },
)

# 自动发现 tasks（autodiscover 会在 worker 启动后再 import task 模块，不会触发循环导入）
celery_app.autodiscover_tasks(["app.tasks"])
