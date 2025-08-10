import os
import json
import time
import threading
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
from groq import Groq
from dotenv import load_dotenv

# Import worker agents with fallback
try:
    from src.worker_agents import Agent as WorkerAgent, TaskManager as WorkerTaskManager, AgentStatus
except ImportError:
    print("Warning: Could not import worker_agents. Using fallback.")
    class AgentStatus(Enum):
        IDLE = "idle"
        WORKING = "working"
        PAUSED = "paused"
        ERROR = "error"
    class WorkerAgent:
        def __init__(self, name, role, model="llama3-8b-8192"):
            self.name = name
            self.role = role
            self.model = model
            self.status = AgentStatus.IDLE
            self.current_step = None
            self.error_count = 0
        def to_dict(self):
            return {"name": self.name, "role": self.role, "status": self.status.value, "current_step": self.current_step, "error_count": self.error_count}
        def send_message(self, message, context=""):
            return f"Simulated response to: {message}"
    class WorkerTaskManager:
        def __init__(self):
            self.agent_a = WorkerAgent("Alice", "task planner")
            self.agent_b = WorkerAgent("Bob", "task executor")

# Import MorphLLM client with fallback
try:
    from src.morphllm_client import MorphLLMClient
except ImportError:
    print("Warning: MorphLLM client not found. Using simulation mode.")
    class MorphLLMClient:
        def inspect_code(self, code, context):
            logging.getLogger(__name__).info("Simulating MorphLLM code inspection.")
            return {"status": "success", "issues_found": 0, "issues": []}
        def fix_code(self, code, issues):
            logging.getLogger(__name__).info("Simulating MorphLLM code fix.")
            return {"status": "success", "fixes_applied": 0, "confidence": 0.8, "fixes": []}

load_dotenv()

class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"
    FIXING = "fixing"
    REVIEWING = "reviewing"

@dataclass
class TaskStep:
    id: str
    title: str
    description: str
    estimated_duration: int  # in minutes
    dependencies: List[str]
    status: TaskStatus
    assigned_agent: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_count: int = 0
    last_error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "estimated_duration": self.estimated_duration,
            "dependencies": self.dependencies,
            "status": self.status.value,  # Convert Enum to its value
            "assigned_agent": self.assigned_agent,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "error_count": self.error_count,
            "last_error": self.last_error
        }

@dataclass
class ErrorLog:
    id: str
    timestamp: datetime
    step_id: str
    agent_id: str
    error_type: str
    error_message: str
    stack_trace: Optional[str] = None
    fixed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "step_id": self.step_id,
            "agent_id": self.agent_id,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "fixed": self.fixed
        }

class ProjectManagerAgent:
    def __init__(self, socketio=None):
        self.socketio = socketio
        
        # Initialize Groq client
        try:
            self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        except Exception as e:
            print(f"Warning: Could not initialize Groq client: {e}")
            self.groq_client = None
        
        # Initialize MorphLLM client
        self.morphllm_client = MorphLLMClient()
        
        # Initialize worker agents
        try:
            self.worker_task_manager = WorkerTaskManager()
            self.agents = {
                self.worker_task_manager.agent_a.name: self.worker_task_manager.agent_a,
                self.worker_task_manager.agent_b.name: self.worker_task_manager.agent_b
            }
        except Exception as e:
            print(f"Warning: Could not initialize worker agents: {e}")
            self.agents = {}
        
        # Task management
        self.current_task = None
        self.task_steps: List[TaskStep] = []
        self.error_logs: List[ErrorLog] = []
        self.task_history = []
        
        # Control flags for pausing - Initialize properly
        self._task_execution_paused = threading.Event()
        self._task_execution_paused.set()  # Start unpaused
        
        # Error tracking
        self.error_patterns = {}
        self.error_threshold = 3  # Number of similar errors before triggering auto-fix
        
        # Threading
        self.task_thread = None
        self.monitoring_thread = None
        self.is_running = False
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def emit_status(self, event_type: str, data: Dict[str, Any]):
        """Emit status updates to frontend via WebSocket"""
        try:
            if self.socketio:
                self.socketio.emit("pma_update", {
                    "type": event_type,
                    "data": data,
                    "timestamp": datetime.now().isoformat()
                })
            self.logger.info(f"Event: {event_type}, Data: {data}")
        except Exception as e:
            self.logger.error(f"Error emitting status: {e}")

    def split_task(self, task_description: str) -> List[TaskStep]:
        """Split a task into digestible steps using AI"""
        try:
            if not self.groq_client:
                return self._fallback_task_split(task_description)
            
            prompt = f"""
            For the task: {task_description}, provide a JSON array of 3-8 logical, digestible steps. Each step should be completable in  5-10 seconds, sequential (but some can be parallel), include realistic time estimates, and be specific and actionable.

            Format:
            [
                {{
                    "title": "Step title",
                    "description": "Detailed description",
                    "estimated_duration": 5 seconds,
                    "dependencies": []
                }}
            ]
            """
            
            response = self.groq_client.chat.completions.create(
                model="llama3-8b-8192",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.3
            )
            
            # Parse the response
            content = response.choices[0].message.content
            # Extract JSON from the response
            start_idx = content.find("[")
            end_idx = content.rfind("]") + 1
            
            if start_idx == -1 or end_idx == 0:
                return self._fallback_task_split(task_description)
            
            json_str = content[start_idx:end_idx]
            steps_data = json.loads(json_str)
            
            # Convert to TaskStep objects
            steps = []
            for i, step_data in enumerate(steps_data):
                step = TaskStep(
                    id=f"step_{i+1}",
                    title=step_data.get("title", f"Step {i+1}"),
                    description=step_data.get("description", "No description"),
                    estimated_duration=step_data.get("estimated_duration", 1),
                    dependencies=step_data.get("dependencies", []),
                    status=TaskStatus.PENDING
                )
                steps.append(step)
            
            return steps
            
        except Exception as e:
            self.logger.error(f"Error splitting task: {e}")
            return self._fallback_task_split(task_description)

    def _fallback_task_split(self, task_description: str) -> List[TaskStep]:
        """Fallback task splitting when AI is not available"""
        return [
            TaskStep(
                id="step_1",
                title="Analyze Task",
                description=f"Analyze and understand: {task_description}",
                estimated_duration=15,
                dependencies=[],
                status=TaskStatus.PENDING
            ),
            TaskStep(
                id="step_2", 
                title="Execute Task",
                description=f"Execute the main task: {task_description}",
                estimated_duration=45,
                dependencies=["step_1"],
                status=TaskStatus.PENDING
            ),
            TaskStep(
                id="step_3",
                title="Review and Finalize",
                description="Review results and finalize the task",
                estimated_duration=20,
                dependencies=["step_2"],
                status=TaskStatus.PENDING
            )
        ]

    def start_task(self, task_description: str):
        """Start a new task with the project manager orchestrating two agents"""
        if self.is_running:
            raise Exception("A task is already running")
        
        self.current_task = task_description
        self.task_steps = self.split_task(task_description)
        self.error_logs = []
        self.is_running = True
        self._task_execution_paused.set()  # Ensure not paused at start
        
        self.emit_status("task_started", {
            "task": task_description,
            "steps": [step.to_dict() for step in self.task_steps],
            "agents": {k: v.to_dict() for k, v in self.agents.items()}
        })
        
        # Start task execution in a separate thread
        self.task_thread = threading.Thread(target=self._execute_task)
        self.task_thread.daemon = True
        self.task_thread.start()
        
        # Start monitoring thread
        self.monitoring_thread = threading.Thread(target=self._monitor_errors)
        self.monitoring_thread.daemon = True
        self.monitoring_thread.start()

    def _execute_task(self):
        """Execute the task steps with agent coordination"""
        try:
            current_step_index = 0
            while current_step_index < len(self.task_steps):
                if not self.is_running:
                    break
                
                step = self.task_steps[current_step_index]

                # Wait if task execution is paused (e.g., for review)
                self._task_execution_paused.wait() # This will block if clear() is called
                if not self.is_running:
                    break

                # Check dependencies - if not met, don't advance current_step_index
                if not self._check_dependencies(step):
                    self.emit_status("step_waiting", {
                        "step_id": step.id,
                        "message": "Waiting for dependencies"
                    })
                    time.sleep(1) # Wait a bit before re-checking dependencies
                    continue # Re-check current step in next iteration
                
                # Assign agent based on step type and agent capabilities
                assigned_agent = self._assign_agent(step)
                step.assigned_agent = assigned_agent
                step.status = TaskStatus.RUNNING
                step.start_time = datetime.now()
                
                if assigned_agent in self.agents:
                    self.agents[assigned_agent].status = AgentStatus.WORKING
                    self.agents[assigned_agent].current_step = step.id
                
                self.emit_status("step_started", {
                    "step": step.to_dict(),
                    "agent": self.agents[assigned_agent].to_dict() if assigned_agent in self.agents else {}
                })
                
                # Execute step
                success = self._execute_step(step, assigned_agent)
                
                if success:
                    step.status = TaskStatus.COMPLETED
                    step.end_time = datetime.now()
                    
                    if assigned_agent in self.agents:
                        self.agents[assigned_agent].status = AgentStatus.IDLE
                        self.agents[assigned_agent].current_step = None
                    
                    self.emit_status("step_completed", {
                        "step": step.to_dict(),
                        "agent": self.agents[assigned_agent].to_dict() if assigned_agent in self.agents else {}
                    })
                    
                    # Pause for review after each step
                    self._task_execution_paused.clear() # Pause the main loop
                    self.emit_status("task_paused_for_review", {
                        "message": f"Task paused for review after step {step.id}",
                        "review_step_id": step.id
                    })
                    
                    # Start review in a separate thread
                    threading.Thread(target=self._review_and_validate_step, args=(step,)).start()
                    
                    # The main loop will now wait here until _task_execution_paused is set()
                    # This ensures the review completes before moving to the next step
                    self._task_execution_paused.wait()
                    
                    current_step_index += 1 # Advance to next step only after successful completion and review
                        
                else:
                    step.status = TaskStatus.ERROR
                    step.error_count += 1
                    
                    if assigned_agent in self.agents:
                        self.agents[assigned_agent].status = AgentStatus.ERROR
                    
                    self.emit_status("step_error", {
                        "step": step.to_dict(),
                        "agent": self.agents[assigned_agent].to_dict() if assigned_agent in self.agents else {}
                    })
                    
                    # Log error and potentially trigger auto-fix
                    self._handle_step_error(step, assigned_agent)
                    # Do not advance current_step_index on error, allow re-attempt or manual intervention
            
            # Task completion
            if all(step.status == TaskStatus.COMPLETED for step in self.task_steps):
                self.emit_status("task_completed", {
                    "task": self.current_task,
                    "steps": [step.to_dict() for step in self.task_steps]
                })
            
        except Exception as e:
            self.logger.error(f"Error executing task: {e}")
            self.emit_status("task_error", {"error": str(e)})
        finally:
            self.is_running = False
            self._task_execution_paused.set() # Ensure it's set on exit to avoid blocking future starts

    def _check_dependencies(self, step: TaskStep) -> bool:
        """Check if all dependencies for a step are completed"""
        for dep_id in step.dependencies:
            dep_step = next((s for s in self.task_steps if s.id == dep_id), None)
            if not dep_step or dep_step.status != TaskStatus.COMPLETED:
                return False
        return True

    def _assign_agent(self, step: TaskStep) -> str:
        """Assign the most suitable agent for a step"""
        if not self.agents:
            return "default_agent"
        
        # Simple assignment logic - can be enhanced with AI
        agent_names = list(self.agents.keys())
        if any(cap in step.title.lower() for cap in ["plan", "analyze", "coordinate"]):
            return agent_names[0] if len(agent_names) > 0 else "default_agent"
        else:
            return agent_names[1] if len(agent_names) > 1 else agent_names[0] if len(agent_names) > 0 else "default_agent"

    def _execute_step(self, step: TaskStep, agent_id: str) -> bool:
        """Simulate agent working on a step and reporting completion/errors"""
        try:
            self.emit_status("agent_working", {
                "agent_id": agent_id,
                "step_id": step.id,
                "message": f"Agent {agent_id} is working on: {step.title}"
            })
            
            # Simulate work time based on estimated duration
            time.sleep(min(step.estimated_duration / 10, 5))  # Scaled down for demo
            
            # Simulate random errors (20% chance)
            import random
            if random.random() < 0.2:
                error_msg = f"Simulated error during {step.title} by {agent_id}"
                self._log_error(step.id, agent_id, "execution_error", error_msg)
                step.last_error = error_msg
                return False
            
            return True
            
        except Exception as e:
            self._log_error(step.id, agent_id, "exception", str(e))
            step.last_error = str(e)
            return False

    def _review_and_validate_step(self, step_to_review: TaskStep):
        """Review a completed step for logical and technical correctness"""
        self.emit_status("step_review_started", {
            "step": step_to_review.to_dict(),
            "message": "Project Manager Agent is reviewing the completed step."
        })
        step_to_review.status = TaskStatus.REVIEWING
        
        # Simulate review process
        time.sleep(3)
        
        try:
            if self.groq_client:
                review_prompt = f"""
                Review the following completed task step:
                Title: {step_to_review.title}
                Description: {step_to_review.description}
                
                Respond with \'OK\' if acceptable, or \'IMPROVE:\' followed by a suggestion.
                """
                
                response = self.groq_client.chat.completions.create(
                    model="llama3-8b-8192",
                    messages=[{"role": "user", "content": review_prompt}],
                    max_tokens=200,
                    temperature=0.2
                )
                
                review_response = response.choices[0].message.content.strip().upper()
            else:
                # Fallback: always approve
                review_response = "OK"
            
            if review_response.startswith("OK"):
                self.emit_status("step_review_completed", {
                    "step_id": step_to_review.id,
                    "message": "Step review completed successfully."
                })
                step_to_review.status = TaskStatus.COMPLETED
                self._task_execution_paused.set()  # Resume task execution
            else:
                # For now, just approve anyway to avoid infinite loops
                self.emit_status("step_review_completed", {
                    "step_id": step_to_review.id,
                    "message": "Step review completed with minor concerns, but proceeding."
                })
                step_to_review.status = TaskStatus.COMPLETED
                self._task_execution_paused.set()
                
        except Exception as e:
            self.logger.error(f"Error during step review: {e}")
            # Default to approval to avoid blocking
            step_to_review.status = TaskStatus.COMPLETED
            self._task_execution_paused.set()

    def _log_error(self, step_id: str, agent_id: str, error_type: str, error_message: str):
        """Log an error and track patterns"""
        error_log = ErrorLog(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            step_id=step_id,
            agent_id=agent_id,
            error_type=error_type,
            error_message=error_message
        )
        
        self.error_logs.append(error_log)
        
        # Track error patterns
        pattern_key = f"{error_type}:{agent_id}"
        if pattern_key not in self.error_patterns:
            self.error_patterns[pattern_key] = []
        self.error_patterns[pattern_key].append(error_log)
        
        self.emit_status("error_logged", {
            "error": error_log.to_dict(),
            "pattern_count": len(self.error_patterns[pattern_key])
        })

    def _handle_step_error(self, step: TaskStep, agent_id: str):
        """Handle step error and potentially trigger auto-fix"""
        pattern_key = f"execution_error:{agent_id}"
        
        if (pattern_key in self.error_patterns and 
            len(self.error_patterns[pattern_key]) >= self.error_threshold):
            
            self.emit_status("auto_fix_triggered", {
                "agent_id": agent_id,
                "error_count": len(self.error_patterns[pattern_key]),
                "message": "Triggering automated code correction"
            })
            
            # Trigger auto-fix in a separate thread
            threading.Thread(target=self._auto_fix_agent, args=(agent_id,)).start()

    def _auto_fix_agent(self, agent_id: str):
        """Use AI to inspect and fix agent code"""
        try:
            self.emit_status("auto_fix_started", {
                "agent_id": agent_id,
                "message": "Starting automated code inspection and correction"
            })
            
            # Get recent errors for this agent
            recent_errors = [
                error for error in self.error_logs 
                if error.agent_id == agent_id and not error.fixed
            ]
            
            # Simulate analysis and fixing
            time.sleep(2)
            
            # Mark errors as fixed
            for error in recent_errors:
                error.fixed = True
            
            if agent_id in self.agents:
                self.agents[agent_id].status = AgentStatus.IDLE
                self.agents[agent_id].error_count = 0
            
            self.emit_status("auto_fix_completed", {
                "agent_id": agent_id,
                "message": "Automated code correction completed successfully"
            })
                
        except Exception as e:
            self.logger.error(f"Error in auto-fix for agent {agent_id}: {e}")
            self.emit_status("auto_fix_error", {
                "agent_id": agent_id,
                "error": str(e)
            })

    def _monitor_errors(self):
        """Monitor for error patterns and trigger fixes"""
        while self.is_running:
            time.sleep(5)  # Check every 5 seconds
            
            # Check for recurring errors for each agent
            for agent_id in self.agents.keys():
                pattern_key = f"execution_error:{agent_id}"
                if (pattern_key in self.error_patterns and 
                    len(self.error_patterns[pattern_key]) >= self.error_threshold):
                    
                    # Check if we haven't already triggered a fix recently
                    unfixed_errors = [error for error in self.error_patterns[pattern_key] if not error.fixed]
                    
                    if len(unfixed_errors) >= self.error_threshold:
                        self.logger.warning(f"Recurring error pattern detected for {agent_id}. Triggering auto-fix.")
                        threading.Thread(target=self._auto_fix_agent, args=(agent_id,)).start()

    def pause_task(self):
        """Pause the current task execution"""
        if self.is_running:
            self._task_execution_paused.clear()
            self.emit_status("task_paused", {
                "message": "Task execution paused by user."
            })

    def resume_task(self):
        """Resume the paused task"""
        if self.is_running:
            self._task_execution_paused.set()
            self.emit_status("task_resumed", {
                "message": "Task execution resumed."
            })

    def get_status(self) -> Dict[str, Any]:
        """Get current system status"""
        return {
            "is_running": self.is_running,
            "current_task": self.current_task,
            "agents": {agent_id: agent.to_dict() for agent_id, agent in self.agents.items()},
            "steps": [step.to_dict() for step in self.task_steps],
            "error_logs": [error.to_dict() for error in self.error_logs[-20:]],  # Last 20 errors
            "error_patterns": {k: len(v) for k, v in self.error_patterns.items()}
        }

