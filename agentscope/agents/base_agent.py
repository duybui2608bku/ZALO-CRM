# -*- coding: utf-8 -*-
"""
Base Agent - Class nền cho tất cả Agent phòng ban.
Cung cấp:
  - Load prompt từ file .txt
  - Khởi tạo model (SmartRouter hoặc riêng)
  - Memory management (load/save per-user)
  - Toolkit management (shared + private tools)
"""
import os
import json
from agentscope.agent import ReActAgent
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.message import Msg
from agentscope.tool import Toolkit

from config.settings import PROMPTS_DIR, MEMORY_DIR


class BaseAgent:
    """Base class cho tất cả Agent trong hệ thống Multi-Agent.
    
    Mỗi agent có:
    - Tên phòng ban (department)
    - Prompt file riêng
    - Toolkit gồm shared tools + private tools
    - SmartRouter model (tự chọn cheap/strong tùy task)
    """
    
    def __init__(
        self,
        department: str,
        prompt_file: str,
        model,
        shared_tools: list = None,
        private_tools: list = None,
        max_iters: int = 10,
    ):
        """
        Args:
            department: Tên phòng ban (hr, mkt, media, sales, admin)
            prompt_file: Tên file prompt trong config/prompts/ (VD: hr_prompt.txt)
            model: Model instance (SmartRouterModel hoặc OpenAIChatModel)
            shared_tools: Danh sách tool function CHUNG (tất cả agent đều dùng)
            private_tools: Danh sách tool function RIÊNG (chỉ phòng ban này dùng)
            max_iters: Số vòng suy nghĩ tối đa cho ReActAgent
        """
        self.department = department
        self.prompt_file = prompt_file
        self.model = model
        self.max_iters = max_iters
        
        # Load system prompt
        self.sys_prompt = self._load_prompt()
        
        # Tạo toolkit tổng hợp (shared + private)
        self.toolkit = Toolkit()
        if shared_tools:
            for tool_fn in shared_tools:
                self.toolkit.register_tool_function(tool_fn)
        if private_tools:
            for tool_fn in private_tools:
                self.toolkit.register_tool_function(tool_fn)
        
        # Cache agents theo user_id (mỗi user 1 agent instance để giữ memory)
        self._agents: dict[str, ReActAgent] = {}
    
    def _load_prompt(self) -> str:
        """Load prompt từ file .txt trong config/prompts/"""
        prompt_path = os.path.join(PROMPTS_DIR, self.prompt_file)
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            print(f"⚠️ Không tìm thấy prompt file: {prompt_path}")
            return f"Bạn là trợ lý AI phòng {self.department}. Hãy hỗ trợ nhân viên chuyên nghiệp."
    
    def get_agent(self, user_id: str = "default") -> ReActAgent:
        """Lấy hoặc tạo ReActAgent cho user_id cụ thể.
        
        Mỗi user có 1 agent riêng để duy trì memory (lịch sử chat).
        """
        if user_id not in self._agents:
            agent = ReActAgent(
                name=f"{self.department.upper()}_{user_id}",
                sys_prompt=self.sys_prompt,
                model=self.model,
                formatter=OpenAIChatFormatter(),
                memory=InMemoryMemory(),
                toolkit=self.toolkit,
                max_iters=self.max_iters,
            )
            
            # Load memory từ disk nếu có
            self._load_memory(agent, user_id)
            self._agents[user_id] = agent
        
        return self._agents[user_id]
    
    async def process(self, user_id: str, message: str, context: str = "") -> str:
        """Xử lý tin nhắn đầu vào và trả về phản hồi.
        
        Args:
            user_id: Zalo UID hoặc group_id
            message: Nội dung tin nhắn
            context: Thông tin ngữ cảnh bổ sung (hồ sơ nhân viên, metadata...)
            
        Returns:
            Nội dung phản hồi (string)
        """
        agent = self.get_agent(user_id)
        
        # Ghép context vào message
        full_content = message
        if context:
            full_content += f"\n\n{context}"
        
        user_msg = Msg(name=user_id, content=full_content, role="user")
        
        try:
            agent_msg = await agent(user_msg)
            
            # Lưu memory sau mỗi lần trả lời
            self._save_memory(agent, user_id)
            
            # Trích xuất text từ response
            return self._extract_text(agent_msg)
            
        except Exception as e:
            print(f"❌ Lỗi Agent [{self.department}] cho user {user_id}: {e}")
            return f"Xin lỗi, phòng {self.department} đang gặp sự cố kỹ thuật. Vui lòng thử lại!"
    
    def _extract_text(self, agent_msg) -> str:
        """Trích xuất text thuần từ AgentScope message response."""
        content = ""
        if hasattr(agent_msg, "content"):
            if isinstance(agent_msg.content, list):
                for block in agent_msg.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        content += block.get("text", "")
                    elif hasattr(block, "text"):
                        content += block.text
            elif isinstance(agent_msg.content, str):
                content = agent_msg.content
            else:
                content = str(agent_msg.content)
        elif isinstance(agent_msg, dict):
            content = str(agent_msg.get("content", ""))
        
        if not content and hasattr(agent_msg, "get_text_content"):
            try:
                content = agent_msg.get_text_content()
            except:
                pass
        
        return content
    
    def _load_memory(self, agent: ReActAgent, user_id: str):
        """Load memory từ file JSON (lưu trữ lâu dài)"""
        memory_file = os.path.join(MEMORY_DIR, f"{self.department}_{user_id}.json")
        if os.path.exists(memory_file):
            try:
                with open(memory_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
                    agent.memory.load_state_dict(state)
            except Exception as e:
                print(f"⚠️ Lỗi load memory [{self.department}/{user_id}]: {e}")
    
    def _save_memory(self, agent: ReActAgent, user_id: str):
        """Lưu memory xuống file JSON"""
        memory_file = os.path.join(MEMORY_DIR, f"{self.department}_{user_id}.json")
        try:
            with open(memory_file, "w", encoding="utf-8") as f:
                json.dump(agent.memory.state_dict(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Lỗi save memory [{self.department}/{user_id}]: {e}")
