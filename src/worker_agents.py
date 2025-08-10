import os
from groq import Groq
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum

class AgentStatus(Enum):
    IDLE = "idle"
    WORKING = "working"
    PAUSED = "paused"
    ERROR = "error"

class Agent:
    def __init__(self, name, role, model="gemma2-9b-it", id=None, folder_path=None, status=None, capabilities=None):
        self.id = id if id else name.lower().replace(" ", "_")
        self.name = name
        self.role = role
        self.model = model
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.conversation_history = []
        self.folder_path = folder_path # This will be used for code inspection/fixing
        self._status = status if status else AgentStatus.IDLE
        self.current_step = None
        self.capabilities = capabilities if capabilities else []
        self.error_count = 0
        self.last_activity = None

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, new_status):
        self._status = new_status
        self.last_activity = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert agent to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'role': self.role,
            'folder_path': self.folder_path,
            'status': self.status.value,  # Convert enum to string
            'capabilities': self.capabilities,
            'current_step': self.current_step,
            'error_count': self.error_count,
            'last_activity': self.last_activity.isoformat() if self.last_activity else None
        }
    
    def send_message(self, message, context=""):
        """Send a message to the agent and get a response"""
        try:
            system_prompt = f"You are {self.name}, a {self.role}. {context}. BE REALLY CONCISE. DO NOT INCLUDE ANY FILLER WORD OR CONVERSATION. just answer the question given."
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message}
            ]
            
            # Add conversation history
            for msg in self.conversation_history[-5:]:  # Keep last 5 messages
                messages.append(msg)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=150,
                temperature=0.7
            )
            
            response_content = response.choices[0].message.content
            
            # Add to conversation history
            self.conversation_history.append({"role": "user", "content": message})
            self.conversation_history.append({"role": "assistant", "content": response_content})
            
            return response_content
            
        except Exception as e:
            return f"Error: {str(e)}"

class TaskManager:
    def __init__(self, socketio=None):
        self.socketio = socketio
        self.agent_a = Agent(
            name="Alice", 
            role="task planner and coordinator",
            id="agent1",
            folder_path=os.getenv("AGENT_FOLDER_1", "agent_folder_1"),
            capabilities=["planning", "analysis", "coordination"]
        )
        self.agent_b = Agent(
            name="Bob", 
            role="task executor and problem solver",
            id="agent2",
            folder_path=os.getenv("AGENT_FOLDER_2", "agent_folder_2"),
            capabilities=["execution", "implementation", "testing"]
        )


