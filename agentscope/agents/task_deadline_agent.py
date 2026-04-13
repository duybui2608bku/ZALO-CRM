# -*- coding: utf-8 -*-
"""
Task & Deadline Agent - Quản đốc tiến độ
Giao việc, theo dõi, nhắc nhở, cập nhật trạng thái task
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools
from tools.shared.zalo_tools import send_zalo_to_group

# Task-specific tools
from tools.task_tools import (
    giao_viec,
    cap_nhat_trang_thai_task,
    get_employee_tasks,
)


class TaskDeadlineAgent(BaseAgent):
    """Agent chuyên trách quản lý Task & Deadline"""
    
    def __init__(self, model=None):
        super().__init__(
            department="task",
            prompt_file="task_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                send_zalo_to_group,
            ],
            private_tools=[
                giao_viec,
                cap_nhat_trang_thai_task,
                get_employee_tasks,
            ],
            max_iters=10,
        )
