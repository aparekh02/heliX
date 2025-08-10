# heliX

An intelligent AI-powered project management system that orchestrates multiple agents to complete complex tasks with automatic error detection, correction, and recovery, EVEN FIXING AGENTS THAT ARE REPEATEDLY BUGGING.

## Features

### Core Capabilities
- **Intelligent Task Splitting**: Automatically breaks down complex tasks into manageable steps
- **Multi-Agent Orchestration**: Coordinates two specialized agents working collaboratively
- **Real-time Monitoring**: Live dashboard showing task progress, agent status, and system health
- **Error Detection & Recovery**: Continuous monitoring with automatic error pattern detection
- **AI-Powered Code Correction**: Integration with Groq AI and MorphLLM for intelligent code fixes
- **Pause/Resume Functionality**: Full control over task execution with state preservation

### Agent Architecture
- **Agent 1**: Specialized in planning, analysis, and coordination
- **Agent 2**: Focused on execution, implementation, and testing
- **Project Manager Agent**: Orchestrates workflow, monitors errors, and triggers corrections

### Technology Stack
- **Backend**: Flask with Socket.IO for real-time communication
- **Frontend**: React with Tailwind CSS and shadcn/ui components
- **AI Integration**: Groq API for task analysis and MorphLLM for code inspection
- **Real-time Updates**: WebSocket-based live dashboard updates

## Setup Instructions

### Prerequisites
- Python 3.11+
- Node.js 20+
- Groq API key
- MorphLLM API key (optional - system works in simulation mode without it)

### Installation

1. **Extract the project**:
   ```bash
   tar -xzf project-manager-agent.tar.gz
   cd project-manager-agent
   ```

2. **Set up the Python environment**:
   ```bash
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   Edit the `.env` file and add your API keys:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   MORPHLLM_API_KEY=your_morphllm_api_key_here
   AGENT_FOLDER_1=agent_folder_1
   AGENT_FOLDER_2=agent_folder_2
   ```

4. **Start the application**:
   ```bash
   python src/main.py
   ```

5. **Access the dashboard**:
   Open your browser and navigate to `http://localhost:5000`

## Usage Guide

### Starting a Task
1. Enter a complex task description in the "Task Description" field
2. Click the "Start" button to begin execution
3. Monitor progress in real-time through the dashboard tabs

### Dashboard Tabs

#### Overview
- System metrics and real-time activity feed
- Active agents, completed steps, error patterns, and auto-fixes counters
- Live updates showing task progress and system events

#### Agents
- Individual agent status and capabilities
- Current step assignments and error counts
- Agent folder paths and activity monitoring

#### Task Steps
- Detailed breakdown of task execution phases
- Step status, duration estimates, and error tracking
- Timeline view of task progression

#### Logs & Errors
- Recent error logs with timestamps and context
- Error pattern detection and frequency analysis
- Fixed vs. unfixed error tracking

### Control Features
- **Pause**: Temporarily halt task execution while preserving state
- **Resume**: Continue execution from the last completed step
- **Real-time Monitoring**: Live updates without page refresh

## Architecture Details

### Task Splitting Algorithm
The Project Manager Agent uses Groq AI to intelligently analyze complex tasks and break them down into:
- Sequential steps with clear dependencies
- Estimated durations and complexity assessments
- Agent assignments based on capabilities
- Error-prone areas requiring extra monitoring

### Error Handling System
1. **Continuous Monitoring**: All agent activities are logged and analyzed
2. **Pattern Detection**: Recurring errors trigger automatic investigation
3. **AI-Powered Analysis**: Groq AI analyzes error contexts and suggests solutions
4. **Code Correction**: MorphLLM inspects and fixes problematic code automatically
5. **Recovery Mechanisms**: Automatic retry with corrections applied

### Real-time Communication
- WebSocket connections for instant updates
- Event-driven architecture for responsive UI
- Efficient state synchronization between backend and frontend

## Configuration Options

### Agent Folders
Specify custom paths for agent code in the `.env` file:
```env
AGENT_FOLDER_1=/path/to/first/agent
AGENT_FOLDER_2=/path/to/second/agent
```

### Error Thresholds
The system automatically triggers fixes when:
- An agent encounters 3+ errors of the same type
- Error patterns repeat across multiple steps
- Critical failures block task progression

### API Integration
- **Groq API**: Used for task analysis and error investigation
- **MorphLLM API**: Handles code inspection and automated fixes
- **Simulation Mode**: System works without MorphLLM for demonstration

## Troubleshooting

### Common Issues

1. **API Key Errors**:
   - Ensure your Groq API key is valid and has sufficient credits
   - MorphLLM key is optional - system runs in simulation mode without it

2. **Connection Issues**:
   - Check that Flask server is running on port 5000
   - Verify no firewall blocking WebSocket connections

3. **Task Execution Failures**:
   - Review error logs in the "Logs & Errors" tab
   - Check agent folder paths in configuration
   - Ensure sufficient system resources

### Debug Mode
Start the application with debug logging:
```bash
FLASK_DEBUG=1 python src/main.py
```

## Development

### Project Structure
```
project-manager-agent/
├── src/
│   ├── main.py                 # Flask application entry point
│   ├── project_manager.py      # Core PMA logic
│   ├── morphllm_client.py      # MorphLLM integration
│   ├── routes/
│   │   └── project_manager.py  # API endpoints
│   └── static/                 # Built React frontend
├── venv/                       # Python virtual environment
├── requirements.txt            # Python dependencies
├── .env                        # Environment configuration
└── README.md                   # This file
```

### Extending the System
- Add new agent types by extending the `Agent` class
- Implement custom error handlers in the `ProjectManagerAgent`
- Create additional API endpoints in the routes module
- Enhance the frontend with new dashboard components

## License

This project is provided as-is for demonstration and educational purposes.

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review error logs in the dashboard
3. Ensure all dependencies are properly installed
4. Verify API key configuration

---

**Note**: This system demonstrates advanced AI agent orchestration concepts and should be adapted for production use with appropriate security measures and error handling enhancements.

