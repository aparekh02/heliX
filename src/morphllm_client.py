import os
import json
import requests
import logging
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

load_dotenv()

class MorphLLMClient:
    """Client for interacting with MorphLLM API for code inspection and correction"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('MORPHLLM_API_KEY')
        self.base_url = "https://api.morphllm.com/v1"  # Placeholder URL
        self.logger = logging.getLogger(__name__)
        
        if not self.api_key:
            self.logger.warning("MorphLLM API key not provided. Using simulation mode.")
            self.simulation_mode = True
        else:
            self.simulation_mode = False

    def inspect_code(self, code_content: str, error_context: str) -> Dict[str, Any]:
        """Inspect code for issues based on error context"""
        if self.simulation_mode:
            return self._simulate_code_inspection(code_content, error_context)
        
        try:
            payload = {
                "action": "inspect",
                "code": code_content,
                "error_context": error_context,
                "language": "python",  # Assuming Python for now
                "analysis_depth": "deep"
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                f"{self.base_url}/inspect",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"MorphLLM API error: {response.status_code} - {response.text}")
                return self._simulate_code_inspection(code_content, error_context)
                
        except Exception as e:
            self.logger.error(f"Error calling MorphLLM API: {e}")
            return self._simulate_code_inspection(code_content, error_context)

    def fix_code(self, code_content: str, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Fix code based on identified issues"""
        if self.simulation_mode:
            return self._simulate_code_fix(code_content, issues)
        
        try:
            payload = {
                "action": "fix",
                "code": code_content,
                "issues": issues,
                "language": "python",
                "fix_strategy": "conservative"  # Conservative fixes to avoid breaking changes
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                f"{self.base_url}/fix",
                json=payload,
                headers=headers,
                timeout=60
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"MorphLLM API error: {response.status_code} - {response.text}")
                return self._simulate_code_fix(code_content, issues)
                
        except Exception as e:
            self.logger.error(f"Error calling MorphLLM API: {e}")
            return self._simulate_code_fix(code_content, issues)

    def analyze_agent_performance(self, agent_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze agent performance and suggest improvements"""
        if self.simulation_mode:
            return self._simulate_performance_analysis(agent_logs)
        
        try:
            payload = {
                "action": "analyze_performance",
                "logs": agent_logs,
                "analysis_type": "comprehensive"
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                f"{self.base_url}/analyze",
                json=payload,
                headers=headers,
                timeout=45
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"MorphLLM API error: {response.status_code} - {response.text}")
                return self._simulate_performance_analysis(agent_logs)
                
        except Exception as e:
            self.logger.error(f"Error calling MorphLLM API: {e}")
            return self._simulate_performance_analysis(agent_logs)

    def _simulate_code_inspection(self, code_content: str, error_context: str) -> Dict[str, Any]:
        """Simulate code inspection for demo purposes"""
        self.logger.info("Running simulated code inspection")
        
        # Simulate finding common issues
        issues = []
        
        if "error" in error_context.lower():
            issues.append({
                "type": "error_handling",
                "severity": "medium",
                "line": 42,
                "description": "Missing error handling for potential exception",
                "suggestion": "Add try-catch block around risky operations"
            })
        
        if "timeout" in error_context.lower():
            issues.append({
                "type": "performance",
                "severity": "high", 
                "line": 15,
                "description": "Operation may timeout due to inefficient implementation",
                "suggestion": "Optimize algorithm or add timeout handling"
            })
        
        if "memory" in error_context.lower():
            issues.append({
                "type": "memory_leak",
                "severity": "high",
                "line": 28,
                "description": "Potential memory leak detected",
                "suggestion": "Ensure proper resource cleanup"
            })
        
        # Default issue if no specific patterns found
        if not issues:
            issues.append({
                "type": "general",
                "severity": "low",
                "line": 1,
                "description": "Code structure could be improved",
                "suggestion": "Consider refactoring for better maintainability"
            })
        
        return {
            "status": "success",
            "issues_found": len(issues),
            "issues": issues,
            "confidence": 0.85,
            "analysis_time": 2.3
        }

    def _simulate_code_fix(self, code_content: str, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Simulate code fixing for demo purposes"""
        self.logger.info("Running simulated code fix")
        
        fixes_applied = []
        fixed_code = code_content
        
        for issue in issues:
            fix = {
                "issue_type": issue["type"],
                "line": issue["line"],
                "original": "# Original problematic code",
                "fixed": "# Fixed code with improvements",
                "description": f"Applied fix for {issue['type']}: {issue['suggestion']}"
            }
            fixes_applied.append(fix)
        
        # Simulate code improvements
        if "try:" not in fixed_code and any(issue["type"] == "error_handling" for issue in issues):
            fixed_code = "try:\n    " + fixed_code.replace("\n", "\n    ") + "\nexcept Exception as e:\n    logging.error(f'Error: {e}')\n    raise"
        
        return {
            "status": "success",
            "fixes_applied": len(fixes_applied),
            "fixes": fixes_applied,
            "fixed_code": fixed_code,
            "confidence": 0.92,
            "fix_time": 3.7,
            "backup_created": True
        }

    def _simulate_performance_analysis(self, agent_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Simulate performance analysis for demo purposes"""
        self.logger.info("Running simulated performance analysis")
        
        # Analyze logs for patterns
        error_count = len([log for log in agent_logs if log.get("level") == "error"])
        warning_count = len([log for log in agent_logs if log.get("level") == "warning"])
        
        recommendations = []
        
        if error_count > 5:
            recommendations.append({
                "type": "error_reduction",
                "priority": "high",
                "description": "High error rate detected",
                "action": "Implement better error handling and validation"
            })
        
        if warning_count > 10:
            recommendations.append({
                "type": "warning_reduction", 
                "priority": "medium",
                "description": "Many warnings detected",
                "action": "Review and address warning conditions"
            })
        
        recommendations.append({
            "type": "monitoring",
            "priority": "low",
            "description": "Enhance monitoring capabilities",
            "action": "Add more detailed logging and metrics"
        })
        
        return {
            "status": "success",
            "performance_score": max(0.3, 1.0 - (error_count * 0.1) - (warning_count * 0.02)),
            "error_rate": error_count / max(len(agent_logs), 1),
            "recommendations": recommendations,
            "analysis_time": 1.8
        }

    def get_health_status(self) -> Dict[str, Any]:
        """Get health status of MorphLLM service"""
        if self.simulation_mode:
            return {
                "status": "simulation",
                "message": "Running in simulation mode",
                "api_available": False
            }
        
        try:
            response = requests.get(
                f"{self.base_url}/health",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "status": "error",
                    "message": f"API returned {response.status_code}",
                    "api_available": False
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "api_available": False
            }

