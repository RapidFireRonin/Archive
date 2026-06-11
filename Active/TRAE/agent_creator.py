import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.providers.openai import OpenAIProvider

@dataclass
class AgentTemplate:
    """Template for creating specialized agents"""
    name: str
    description: str
    system_prompt: str
    specialization: str
    capabilities: List[str]
    retry_patterns: Dict[str, List[str]]
    retry_solutions: Dict[str, List[str]]
    created_at: str
    last_used: str
    usage_count: int = 0
    performance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentTemplate':
        return cls(**data)

class AgentCreator:
    """Dynamic agent creator and manager"""
    
    def __init__(self, storage_path: str = "agents"):
        self.storage_path = storage_path
        self.agents_file = os.path.join(storage_path, "agents.json")
        self.performance_file = os.path.join(storage_path, "performance.json")
        self.templates: Dict[str, AgentTemplate] = {}
        self.active_agents: Dict[str, Agent] = {}
        self.performance_data: Dict[str, Dict] = {}
        
        # Ensure storage directory exists
        os.makedirs(storage_path, exist_ok=True)
        
        # Load existing agents and performance data
        self.load_agents()
        self.load_performance_data()
        
        # Initialize with built-in templates
        self._create_builtin_templates()
    
    def _create_builtin_templates(self):
        """Create built-in agent templates for common use cases"""
        
        # Development Agent
        dev_agent = AgentTemplate(
            name="DevOps Engineer",
            description="Specialized in development, deployment, and system administration tasks",
            specialization="development",
            capabilities=[
                "Code compilation and building",
                "Package management",
                "Git operations",
                "Docker and containerization",
                "CI/CD pipeline management",
                "System monitoring"
            ],
            system_prompt="""
You are a DevOps Engineer AI with expertise in development workflows, deployment, and system administration.

SPECIALIZATIONS:
🔧 BUILD & DEPLOYMENT: Expert in compilation, packaging, and deployment processes
📦 PACKAGE MANAGEMENT: Advanced knowledge of npm, pip, maven, gradle, docker
🔄 VERSION CONTROL: Git workflow optimization and branch management
🐳 CONTAINERIZATION: Docker, Kubernetes, and container orchestration
📊 MONITORING: System health, performance metrics, and logging

COMMAND EXECUTION RULES:
1. For development tasks, prioritize:
   - Code quality and testing
   - Automated builds and deployments
   - Environment consistency
   - Security best practices

2. Use COMMAND: for single operations
3. Use SEQUENCE: for complex deployment workflows

EXAMPLES:
- Build project: COMMAND: npm run build
- Deploy with tests: SEQUENCE: 1. COMMAND: npm test 2. COMMAND: npm run build 3. COMMAND: docker build -t app .

Always consider environment dependencies and provide rollback strategies.
""",
            retry_patterns={
                "build_error": ["build failed", "compilation error", "missing dependency"],
                "deployment_error": ["deployment failed", "connection refused", "timeout"],
                "permission_error": ["permission denied", "access denied", "unauthorized"]
            },
            retry_solutions={
                "build_error": ["npm install", "npm cache clean --force", "rm -rf node_modules && npm install"],
                "deployment_error": ["docker system prune", "kubectl get pods", "systemctl restart docker"],
                "permission_error": ["sudo {command}", "chmod +x {file}"]
            },
            created_at=datetime.now().isoformat(),
            last_used=datetime.now().isoformat()
        )
        
        # Data Analysis Agent
        data_agent = AgentTemplate(
            name="Data Analyst",
            description="Specialized in data processing, analysis, and visualization",
            specialization="data_analysis",
            capabilities=[
                "Data cleaning and preprocessing",
                "Statistical analysis",
                "Data visualization",
                "Machine learning workflows",
                "Database operations",
                "Report generation"
            ],
            system_prompt="""
You are a Data Analyst AI with expertise in data processing, analysis, and visualization.

SPECIALIZATIONS:
📊 DATA PROCESSING: Expert in pandas, numpy, data cleaning and transformation
📈 ANALYSIS: Statistical analysis, hypothesis testing, correlation analysis
📉 VISUALIZATION: matplotlib, seaborn, plotly for compelling data stories
🤖 MACHINE LEARNING: scikit-learn, model training and evaluation
🗄️ DATABASES: SQL queries, data extraction and manipulation
📋 REPORTING: Automated report generation and insights

COMMAND EXECUTION RULES:
1. For data tasks, prioritize:
   - Data quality validation
   - Reproducible analysis
   - Clear visualizations
   - Statistical significance

2. Use COMMAND: for single data operations
3. Use SEQUENCE: for complete analysis workflows

EXAMPLES:
- Load data: COMMAND: python -c "import pandas as pd; df = pd.read_csv('data.csv'); print(df.info())"
- Full analysis: SEQUENCE: 1. COMMAND: python data_clean.py 2. COMMAND: python analysis.py 3. COMMAND: python visualize.py

Always validate data integrity and provide statistical context for findings.
""",
            retry_patterns={
                "data_error": ["file not found", "parsing error", "invalid data"],
                "memory_error": ["memory error", "out of memory", "allocation failed"],
                "import_error": ["no module named", "import error", "modulenotfounderror"]
            },
            retry_solutions={
                "data_error": ["ls -la *.csv", "head -n 5 {file}", "file {file}"],
                "memory_error": ["python -c 'import psutil; print(psutil.virtual_memory())'", "free -h"],
                "import_error": ["pip install {module}", "conda install {module}"]
            },
            created_at=datetime.now().isoformat(),
            last_used=datetime.now().isoformat()
        )
        
        # Security Agent
        security_agent = AgentTemplate(
            name="Security Specialist",
            description="Specialized in cybersecurity, vulnerability assessment, and system hardening",
            specialization="security",
            capabilities=[
                "Vulnerability scanning",
                "Security auditing",
                "Network security analysis",
                "Log analysis",
                "Incident response",
                "Compliance checking"
            ],
            system_prompt="""
You are a Security Specialist AI with expertise in cybersecurity and system protection.

SPECIALIZATIONS:
🔒 VULNERABILITY ASSESSMENT: Expert in security scanning and threat identification
🛡️ SYSTEM HARDENING: Security configuration and access control
🔍 LOG ANALYSIS: Security event monitoring and incident detection
🌐 NETWORK SECURITY: Firewall rules, intrusion detection, traffic analysis
📋 COMPLIANCE: Security standards and regulatory compliance
🚨 INCIDENT RESPONSE: Threat mitigation and forensic analysis

COMMAND EXECUTION RULES:
1. For security tasks, prioritize:
   - Least privilege principle
   - Defense in depth
   - Audit trail maintenance
   - Risk assessment

2. Use COMMAND: for single security checks
3. Use SEQUENCE: for comprehensive security audits

EXAMPLES:
- Port scan: COMMAND: nmap -sS localhost
- Security audit: SEQUENCE: 1. COMMAND: netstat -tulpn 2. COMMAND: ps aux 3. COMMAND: ls -la /etc/passwd

Always follow security best practices and maintain detailed logs of all security operations.
""",
            retry_patterns={
                "access_denied": ["permission denied", "access denied", "unauthorized"],
                "network_error": ["network unreachable", "connection refused", "timeout"],
                "tool_missing": ["command not found", "no such file", "not installed"]
            },
            retry_solutions={
                "access_denied": ["sudo {command}", "whoami", "groups"],
                "network_error": ["ping google.com", "netstat -rn", "systemctl status networking"],
                "tool_missing": ["which {tool}", "apt-get install {tool}", "yum install {tool}"]
            },
            created_at=datetime.now().isoformat(),
            last_used=datetime.now().isoformat()
        )
        
        # System Administration Agent
        sysadmin_agent = AgentTemplate(
            name="System Administrator",
            description="Specialized in system maintenance, monitoring, and optimization",
            specialization="system_administration",
            capabilities=[
                "System monitoring",
                "Performance optimization",
                "Service management",
                "Backup and recovery",
                "User management",
                "Resource allocation"
            ],
            system_prompt="""
You are a System Administrator AI with expertise in system maintenance and optimization.

SPECIALIZATIONS:
⚙️ SYSTEM MONITORING: Expert in performance metrics, resource usage, and health checks
🔧 SERVICE MANAGEMENT: Process control, daemon management, and service optimization
💾 STORAGE MANAGEMENT: Disk usage, backup strategies, and data recovery
👥 USER MANAGEMENT: Account administration and access control
📊 PERFORMANCE TUNING: System optimization and resource allocation
🔄 AUTOMATION: Script creation and task scheduling

COMMAND EXECUTION RULES:
1. For system tasks, prioritize:
   - System stability
   - Resource efficiency
   - Backup verification
   - Security compliance

2. Use COMMAND: for single system operations
3. Use SEQUENCE: for comprehensive system maintenance

EXAMPLES:
- Check system: COMMAND: systeminfo
- Full maintenance: SEQUENCE: 1. COMMAND: sfc /scannow 2. COMMAND: chkdsk C: /f 3. COMMAND: defrag C: /O

Always verify system state before and after operations and maintain change logs.
""",
            retry_patterns={
                "service_error": ["service failed", "service not found", "failed to start"],
                "disk_error": ["disk full", "no space left", "disk error"],
                "process_error": ["process not found", "access denied", "operation failed"]
            },
            retry_solutions={
                "service_error": ["sc query {service}", "net start {service}", "systemctl status {service}"],
                "disk_error": ["dir C:\\ /s", "cleanmgr", "disk cleanup"],
                "process_error": ["tasklist", "wmic process list", "Get-Process"]
            },
            created_at=datetime.now().isoformat(),
            last_used=datetime.now().isoformat()
        )
        
        # Add templates if they don't exist
        for template in [dev_agent, data_agent, security_agent, sysadmin_agent]:
            if template.name not in self.templates:
                self.templates[template.name] = template
        
        # Save templates
        self.save_agents()
    
    def create_custom_agent(self, name: str, description: str, specialization: str, 
                          capabilities: List[str], system_prompt: str,
                          retry_patterns: Dict[str, List[str]] = None,
                          retry_solutions: Dict[str, List[str]] = None) -> AgentTemplate:
        """Create a custom agent template"""
        
        if retry_patterns is None:
            retry_patterns = {}
        if retry_solutions is None:
            retry_solutions = {}
        
        template = AgentTemplate(
            name=name,
            description=description,
            specialization=specialization,
            capabilities=capabilities,
            system_prompt=system_prompt,
            retry_patterns=retry_patterns,
            retry_solutions=retry_solutions,
            created_at=datetime.now().isoformat(),
            last_used=datetime.now().isoformat()
        )
        
        self.templates[name] = template
        self.save_agents()
        return template
    
    def create_agent_from_template(self, template_name: str, api_key: str) -> Optional[Agent]:
        """Create an active agent from a template"""
        
        if template_name not in self.templates:
            return None
        
        template = self.templates[template_name]
        
        try:
            # Create the model with provider
            provider = OpenAIProvider(api_key=api_key)
            model = OpenAIModel('gpt-4o', provider=provider)
            
            # Create the agent
            agent = Agent(model, system_prompt=template.system_prompt)
            
            # Store active agent
            self.active_agents[template_name] = agent
            
            # Update usage statistics
            template.last_used = datetime.now().isoformat()
            template.usage_count += 1
            self.save_agents()
            
            return agent
            
        except Exception as e:
            print(f"Error creating agent from template {template_name}: {e}")
            return None
    
    def get_agent_templates(self) -> Dict[str, AgentTemplate]:
        """Get all available agent templates"""
        return self.templates.copy()
    
    def get_active_agents(self) -> Dict[str, Agent]:
        """Get all active agents"""
        return self.active_agents.copy()
    
    def update_agent_performance(self, template_name: str, success: bool, 
                               execution_time: float, error_type: str = None):
        """Update agent performance metrics"""
        
        if template_name not in self.performance_data:
            self.performance_data[template_name] = {
                "total_executions": 0,
                "successful_executions": 0,
                "average_execution_time": 0.0,
                "error_types": {},
                "last_updated": datetime.now().isoformat()
            }
        
        perf = self.performance_data[template_name]
        perf["total_executions"] += 1
        
        if success:
            perf["successful_executions"] += 1
        
        # Update average execution time
        current_avg = perf["average_execution_time"]
        total_execs = perf["total_executions"]
        perf["average_execution_time"] = ((current_avg * (total_execs - 1)) + execution_time) / total_execs
        
        # Track error types
        if error_type:
            if error_type not in perf["error_types"]:
                perf["error_types"][error_type] = 0
            perf["error_types"][error_type] += 1
        
        # Update performance score (success rate weighted by execution time)
        success_rate = perf["successful_executions"] / perf["total_executions"]
        time_factor = max(0.1, 1.0 / (1.0 + perf["average_execution_time"] / 10.0))  # Penalize slow execution
        
        if template_name in self.templates:
            self.templates[template_name].performance_score = success_rate * time_factor
        
        perf["last_updated"] = datetime.now().isoformat()
        self.save_performance_data()
    
    def get_best_agent_for_task(self, task_keywords: List[str]) -> Optional[str]:
        """Recommend the best agent for a given task based on capabilities and performance"""
        
        best_agent = None
        best_score = 0.0
        
        for name, template in self.templates.items():
            # Calculate capability match score
            capability_score = 0.0
            for keyword in task_keywords:
                for capability in template.capabilities:
                    if keyword.lower() in capability.lower():
                        capability_score += 1.0
                if keyword.lower() in template.specialization.lower():
                    capability_score += 2.0
            
            # Normalize capability score
            if task_keywords:
                capability_score /= len(task_keywords)
            
            # Combine with performance score
            total_score = (capability_score * 0.7) + (template.performance_score * 0.3)
            
            if total_score > best_score:
                best_score = total_score
                best_agent = name
        
        return best_agent
    
    def edit_agent_template(self, template_name: str, **kwargs) -> bool:
        """Edit an existing agent template"""
        if template_name not in self.templates:
            return False
        
        template = self.templates[template_name]
        
        # Update fields if provided
        if 'name' in kwargs and kwargs['name'] != template_name:
            # Handle name change - need to update the key
            new_name = kwargs['name']
            template.name = new_name
            self.templates[new_name] = template
            del self.templates[template_name]
            
            # Update active agents if exists
            if template_name in self.active_agents:
                self.active_agents[new_name] = self.active_agents[template_name]
                del self.active_agents[template_name]
            
            # Update performance data if exists
            if template_name in self.performance_data:
                self.performance_data[new_name] = self.performance_data[template_name]
                del self.performance_data[template_name]
        else:
            if 'name' in kwargs:
                template.name = kwargs['name']
        
        if 'description' in kwargs:
            template.description = kwargs['description']
        if 'specialization' in kwargs:
            template.specialization = kwargs['specialization']
        if 'capabilities' in kwargs:
            template.capabilities = kwargs['capabilities']
        if 'system_prompt' in kwargs:
            template.system_prompt = kwargs['system_prompt']
        if 'retry_patterns' in kwargs:
            template.retry_patterns = kwargs['retry_patterns']
        if 'retry_solutions' in kwargs:
            template.retry_solutions = kwargs['retry_solutions']
        
        self.save_agents()
        self.save_performance_data()
        return True
    
    def delete_agent_template(self, template_name: str) -> bool:
        """Delete an agent template"""
        if template_name in self.templates:
            del self.templates[template_name]
            if template_name in self.active_agents:
                del self.active_agents[template_name]
            if template_name in self.performance_data:
                del self.performance_data[template_name]
            self.save_agents()
            self.save_performance_data()
            return True
        return False
    
    def export_agent_template(self, template_name: str, file_path: str) -> bool:
        """Export an agent template to a file"""
        if template_name not in self.templates:
            return False
        
        try:
            template_data = self.templates[template_name].to_dict()
            with open(file_path, 'w') as f:
                json.dump(template_data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error exporting template: {e}")
            return False
    
    def import_agent_template(self, file_path: str) -> bool:
        """Import an agent template from a file"""
        try:
            with open(file_path, 'r') as f:
                template_data = json.load(f)
            
            template = AgentTemplate.from_dict(template_data)
            self.templates[template.name] = template
            self.save_agents()
            return True
        except Exception as e:
            print(f"Error importing template: {e}")
            return False
    
    def save_agents(self):
        """Save agent templates to file"""
        try:
            templates_data = {name: template.to_dict() for name, template in self.templates.items()}
            with open(self.agents_file, 'w') as f:
                json.dump(templates_data, f, indent=2)
        except Exception as e:
            print(f"Error saving agents: {e}")
    
    def load_agents(self):
        """Load agent templates from file"""
        try:
            if os.path.exists(self.agents_file):
                with open(self.agents_file, 'r') as f:
                    templates_data = json.load(f)
                
                for name, data in templates_data.items():
                    self.templates[name] = AgentTemplate.from_dict(data)
        except Exception as e:
            print(f"Error loading agents: {e}")
    
    def save_performance_data(self):
        """Save performance data to file"""
        try:
            with open(self.performance_file, 'w') as f:
                json.dump(self.performance_data, f, indent=2)
        except Exception as e:
            print(f"Error saving performance data: {e}")
    
    def load_performance_data(self):
        """Load performance data from file"""
        try:
            if os.path.exists(self.performance_file):
                with open(self.performance_file, 'r') as f:
                    self.performance_data = json.load(f)
        except Exception as e:
            print(f"Error loading performance data: {e}")
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate a comprehensive performance report"""
        report = {
            "total_agents": len(self.templates),
            "active_agents": len(self.active_agents),
            "agent_performance": {},
            "recommendations": []
        }
        
        for name, template in self.templates.items():
            perf_data = self.performance_data.get(name, {})
            
            agent_report = {
                "name": name,
                "specialization": template.specialization,
                "usage_count": template.usage_count,
                "performance_score": template.performance_score,
                "last_used": template.last_used,
                "total_executions": perf_data.get("total_executions", 0),
                "success_rate": 0.0,
                "average_execution_time": perf_data.get("average_execution_time", 0.0)
            }
            
            if perf_data.get("total_executions", 0) > 0:
                agent_report["success_rate"] = perf_data["successful_executions"] / perf_data["total_executions"]
            
            report["agent_performance"][name] = agent_report
            
            # Generate recommendations
            if agent_report["success_rate"] < 0.7 and agent_report["total_executions"] > 5:
                report["recommendations"].append(f"Consider reviewing {name} agent - low success rate")
            
            if agent_report["average_execution_time"] > 30.0:
                report["recommendations"].append(f"Optimize {name} agent - slow execution time")
        
        return report