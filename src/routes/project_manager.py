from flask import Blueprint, request, jsonify
from flask_socketio import SocketIO
from src.project_manager import ProjectManagerAgent

pm_bp = Blueprint('project_manager', __name__)

# Global project manager instance
project_manager = None

def init_project_manager(socketio):
    """Initialize project manager with socketio instance"""
    global project_manager
    project_manager = ProjectManagerAgent(socketio)

@pm_bp.route('/start_task', methods=['POST'])
def start_task():
    """Start a new task with the project manager"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    data = request.get_json()
    task_description = data.get('task', '')
    
    if not task_description:
        return jsonify({"error": "Task description is required"}), 400
    
    try:
        project_manager.start_task(task_description)
        return jsonify({"message": "Task started", "task": task_description})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@pm_bp.route('/pause_task', methods=['POST'])
def pause_task():
    """Pause the current task"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    try:
        project_manager.pause_task()
        return jsonify({"message": "Task paused"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@pm_bp.route('/resume_task', methods=['POST'])
def resume_task():
    """Resume the paused task"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    try:
        project_manager.resume_task()
        return jsonify({"message": "Task resumed"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@pm_bp.route('/status', methods=['GET'])
def get_status():
    """Get current status of project manager and agents"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    return jsonify(project_manager.get_status())

@pm_bp.route('/agents', methods=['GET'])
def get_agents():
    """Get information about all agents"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    status = project_manager.get_status()
    return jsonify({"agents": status['agents']})

@pm_bp.route('/steps', methods=['GET'])
def get_steps():
    """Get current task steps"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    status = project_manager.get_status()
    return jsonify({"steps": status['steps']})

@pm_bp.route('/errors', methods=['GET'])
def get_errors():
    """Get error logs"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    status = project_manager.get_status()
    return jsonify({
        "error_logs": status['error_logs'],
        "error_patterns": status['error_patterns']
    })

@pm_bp.route('/agent_config', methods=['POST'])
def update_agent_config():
    """Update agent configuration"""
    global project_manager
    
    if not project_manager:
        return jsonify({"error": "Project manager not initialized"}), 500
    
    data = request.get_json()
    agent_id = data.get('agent_id')
    config = data.get('config', {})
    
    if not agent_id or agent_id not in project_manager.agents:
        return jsonify({"error": "Invalid agent ID"}), 400
    
    # Update agent configuration
    agent = project_manager.agents[agent_id]
    if 'folder_path' in config:
        agent.folder_path = config['folder_path']
    if 'capabilities' in config:
        agent.capabilities = config['capabilities']
    
    return jsonify({"message": "Agent configuration updated", "agent": agent.__dict__})

