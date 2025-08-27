"""
LLM Interface for Hugging Face Mistral 7B Integration
Handles model loading, inference, and resource allocation reasoning
"""

import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM, 
    BitsAndBytesConfig,
    pipeline
)
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import re
from loguru import logger
import asyncio
from pathlib import Path

from src.infrastructure.config.settings import settings


class MistralLLMInterface:
    """Interface for Mistral 7B Instruct model for resource allocation reasoning"""
    
    def __init__(self):
        self.model_name = settings.ai_model.model_name
        self.device = settings.ai_model.device
        self.quantization = settings.ai_model.quantization
        self.cache_dir = settings.ai_model.cache_dir
        self.max_new_tokens = settings.ai_model.max_new_tokens
        self.temperature = settings.ai_model.temperature
        self.do_sample = settings.ai_model.do_sample
        
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        self.model_loaded = False
        self.loading_lock = asyncio.Lock()
        
        # Ensure cache directory exists
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
    
    async def initialize(self) -> bool:
        """Initialize and load the Mistral model"""
        async with self.loading_lock:
            if self.model_loaded:
                return True
            
            try:
                logger.info(f"Loading Mistral model: {self.model_name}")
                
                # Configure quantization if enabled
                quantization_config = None
                if self.quantization:
                    quantization_config = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_compute_dtype=torch.float16,
                        bnb_4bit_use_double_quant=True,
                        bnb_4bit_quant_type="nf4"
                    )
                    logger.info("Using 4-bit quantization for memory efficiency")
                
                # Load tokenizer
                self.tokenizer = AutoTokenizer.from_pretrained(
                    self.model_name,
                    cache_dir=self.cache_dir,
                    trust_remote_code=True
                )
                
                if self.tokenizer.pad_token is None:
                    self.tokenizer.pad_token = self.tokenizer.eos_token
                
                logger.info("✅ Tokenizer loaded successfully")
                
                # Load model
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    cache_dir=self.cache_dir,
                    device_map=self.device,
                    quantization_config=quantization_config,
                    torch_dtype=torch.float16,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True
                )
                
                logger.info("✅ Model loaded successfully")
                
                # Create pipeline
                self.pipeline = pipeline(
                    "text-generation",
                    model=self.model,
                    tokenizer=self.tokenizer,
                    device_map=self.device,
                    return_full_text=False,
                    do_sample=self.do_sample,
                    temperature=self.temperature,
                    max_new_tokens=self.max_new_tokens,
                    pad_token_id=self.tokenizer.eos_token_id
                )
                
                logger.info("✅ Pipeline created successfully")
                
                self.model_loaded = True
                
                # Log model info
                if hasattr(self.model, 'get_memory_footprint'):
                    memory_mb = self.model.get_memory_footprint() / 1024 / 1024
                    logger.info(f"Model memory footprint: {memory_mb:.1f} MB")
                
                return True
                
            except Exception as e:
                logger.error(f"❌ Failed to load Mistral model: {e}")
                self.model_loaded = False
                return False
    
    async def shutdown(self):
        """Shutdown and cleanup model resources"""
        try:
            if self.model is not None:
                del self.model
            if self.tokenizer is not None:
                del self.tokenizer
            if self.pipeline is not None:
                del self.pipeline
            
            # Clear CUDA cache if using GPU
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            self.model_loaded = False
            logger.info("✅ Model resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error during model cleanup: {e}")
    
    async def generate_allocation_suggestion(
        self,
        workload_data: Dict[str, Any],
        project_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate resource allocation suggestion using Mistral 7B"""
        
        if not self.model_loaded:
            raise RuntimeError("Model not loaded. Call initialize() first.")
        
        start_time = datetime.now()
        
        try:
            # Build prompt for resource allocation
            prompt = self._build_allocation_prompt(workload_data, project_context)
            
            logger.debug(f"Generated prompt length: {len(prompt)} characters")
            
            # Run inference in thread pool to avoid blocking
            response = await asyncio.get_event_loop().run_in_executor(
                None, self._run_inference, prompt
            )
            
            # Parse the response
            suggestion = self._parse_allocation_response(response)
            
            # Add metadata
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            suggestion["metadata"] = {
                "model_name": self.model_name,
                "processing_time_ms": processing_time,
                "prompt_length": len(prompt),
                "response_length": len(response),
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Generated allocation suggestion in {processing_time}ms")
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Failed to generate allocation suggestion: {e}")
            raise
    
    async def analyze_workload_bottlenecks(
        self,
        team_workload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze workload distribution and identify bottlenecks"""
        
        if not self.model_loaded:
            raise RuntimeError("Model not loaded. Call initialize() first.")
        
        start_time = datetime.now()
        
        try:
            # Build prompt for bottleneck analysis
            prompt = self._build_bottleneck_analysis_prompt(team_workload)
            
            # Run inference
            response = await asyncio.get_event_loop().run_in_executor(
                None, self._run_inference, prompt
            )
            
            # Parse analysis
            analysis = self._parse_bottleneck_response(response)
            
            # Add metadata
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            analysis["metadata"] = {
                "model_name": self.model_name,
                "processing_time_ms": processing_time,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Completed bottleneck analysis in {processing_time}ms")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze bottlenecks: {e}")
            raise
    
    def _run_inference(self, prompt: str) -> str:
        """Run model inference (blocking operation)"""
        try:
            # Generate response
            outputs = self.pipeline(
                prompt,
                max_new_tokens=self.max_new_tokens,
                temperature=self.temperature,
                do_sample=self.do_sample,
                eos_token_id=self.tokenizer.eos_token_id,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            if outputs and len(outputs) > 0:
                return outputs[0]["generated_text"]
            else:
                raise RuntimeError("No output generated from model")
                
        except Exception as e:
            logger.error(f"Model inference failed: {e}")
            raise
    
    def _build_allocation_prompt(
        self, 
        workload_data: Dict[str, Any], 
        project_context: Dict[str, Any]
    ) -> str:
        """Build prompt for resource allocation suggestion"""
        
        # Extract key information
        project_key = project_context.get("project_key", "Unknown")
        total_issues = workload_data.get("total_issues", 0)
        team_members = workload_data.get("individual_workloads", [])
        bottlenecks = workload_data.get("bottlenecks", [])
        underutilized = workload_data.get("underutilized", [])
        critical_issues = workload_data.get("critical_issues", 0)
        
        # Build team summary
        team_summary = ""
        for member in team_members[:5]:  # Limit to top 5 for prompt length
            team_summary += f"- {member['assignee']}: {member['story_points']} story points, {member['total_issues']} issues\n"
        
        prompt = f"""<s>[INST] You are an AI expert in software project resource allocation and workload management. Your task is to analyze the current JIRA project workload and provide specific, actionable resource allocation recommendations.

PROJECT CONTEXT:
- Project: {project_key}
- Total Active Issues: {total_issues}
- Critical/High Priority Issues: {critical_issues}
- Team Size: {len(team_members)}

CURRENT WORKLOAD DISTRIBUTION:
{team_summary}

IDENTIFIED ISSUES:
- Overloaded team members: {', '.join(bottlenecks) if bottlenecks else 'None'}
- Underutilized team members: {', '.join(underutilized) if underutilized else 'None'}
- Workload variance: {workload_data.get('workload_variance', 0):.1f}

Based on this information, provide specific resource allocation recommendations in the following JSON format:

{{
  "recommendations": [
    {{
      "type": "reassign|priority_change|workload_balance",
      "description": "Brief description of the recommendation",
      "from_assignee": "current assignee (if reassignment)",
      "to_assignee": "new assignee (if reassignment)", 
      "issue_criteria": "criteria for issues to be affected",
      "confidence": 0.8,
      "reasoning": "detailed explanation of why this recommendation makes sense",
      "expected_impact": "expected positive impact on team productivity"
    }}
  ],
  "priority_actions": [
    "immediate action needed",
    "another urgent action"
  ],
  "risk_factors": [
    "potential risk or concern",
    "another risk to consider"
  ],
  "success_metrics": [
    "metric to track success",
    "another success indicator"
  ]
}}

Focus on practical, implementable suggestions that will reduce workload variance and improve team productivity. Consider skill sets, current commitments, and issue priorities. [/INST]"""
        
        return prompt
    
    def _build_bottleneck_analysis_prompt(self, team_workload: Dict[str, Any]) -> str:
        """Build prompt for bottleneck analysis"""
        
        team_members = team_workload.get("individual_workloads", [])
        project_key = team_workload.get("project_key", "Unknown")
        
        # Build detailed team analysis
        team_details = ""
        for member in team_members:
            overdue = member.get("overdue_issues", 0)
            due_soon = member.get("due_this_week", 0)
            complexity = member.get("avg_complexity", 0)
            
            team_details += f"""
- {member['assignee']}:
  * Story Points: {member['story_points']}
  * Issues: {member['total_issues']}
  * Overdue: {overdue}
  * Due This Week: {due_soon}
  * Avg Complexity: {complexity:.1f}
  * Status Distribution: {member.get('issues_by_status', {})}
"""
        
        prompt = f"""<s>[INST] You are an AI expert in software project management and team performance analysis. Analyze the following team workload data and identify bottlenecks, risks, and optimization opportunities.

PROJECT: {project_key}

DETAILED TEAM WORKLOAD:
{team_details}

Provide analysis in the following JSON format:

{{
  "bottlenecks": [
    {{
      "team_member": "name",
      "severity": "high|medium|low",
      "issues": ["specific issue", "another issue"],
      "root_causes": ["cause 1", "cause 2"],
      "recommendations": ["action 1", "action 2"]
    }}
  ],
  "opportunities": [
    {{
      "type": "capacity|efficiency|skill_development",
      "description": "opportunity description",
      "team_members": ["member1", "member2"],
      "potential_impact": "impact description"
    }}
  ],
  "risk_assessment": {{
    "deadline_risks": ["risk 1", "risk 2"],
    "quality_risks": ["risk 1", "risk 2"], 
    "team_risks": ["risk 1", "risk 2"]
  }},
  "optimization_suggestions": [
    "suggestion 1",
    "suggestion 2",
    "suggestion 3"
  ]
}}

Focus on identifying real bottlenecks and actionable improvements. [/INST]"""
        
        return prompt
    
    def _parse_allocation_response(self, response: str) -> Dict[str, Any]:
        """Parse allocation recommendation response from the model"""
        try:
            # Extract JSON from the response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                suggestion = json.loads(json_str)
                
                # Validate required fields
                if "recommendations" not in suggestion:
                    suggestion["recommendations"] = []
                
                # Ensure confidence scores are valid
                for rec in suggestion.get("recommendations", []):
                    if "confidence" not in rec or not isinstance(rec["confidence"], (int, float)):
                        rec["confidence"] = 0.5
                    else:
                        # Ensure confidence is between 0 and 1
                        rec["confidence"] = max(0.0, min(1.0, float(rec["confidence"])))
                
                return suggestion
            else:
                # Fallback: create basic structure from text
                return {
                    "recommendations": [],
                    "priority_actions": [],
                    "risk_factors": [],
                    "success_metrics": [],
                    "raw_response": response
                }
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from model response: {e}")
            return {
                "recommendations": [],
                "priority_actions": [],
                "risk_factors": ["Failed to parse model response"],
                "success_metrics": [],
                "raw_response": response,
                "parse_error": str(e)
            }
    
    def _parse_bottleneck_response(self, response: str) -> Dict[str, Any]:
        """Parse bottleneck analysis response from the model"""
        try:
            # Extract JSON from the response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                analysis = json.loads(json_str)
                
                # Validate structure
                required_fields = ["bottlenecks", "opportunities", "risk_assessment", "optimization_suggestions"]
                for field in required_fields:
                    if field not in analysis:
                        analysis[field] = [] if field != "risk_assessment" else {}
                
                return analysis
            else:
                # Fallback structure
                return {
                    "bottlenecks": [],
                    "opportunities": [],
                    "risk_assessment": {
                        "deadline_risks": [],
                        "quality_risks": [],
                        "team_risks": []
                    },
                    "optimization_suggestions": [],
                    "raw_response": response
                }
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse bottleneck analysis: {e}")
            return {
                "bottlenecks": [],
                "opportunities": [],
                "risk_assessment": {"deadline_risks": [], "quality_risks": [], "team_risks": []},
                "optimization_suggestions": [],
                "raw_response": response,
                "parse_error": str(e)
            }
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get current model status and statistics"""
        status = {
            "model_loaded": self.model_loaded,
            "model_name": self.model_name,
            "device": self.device,
            "quantization_enabled": self.quantization,
            "cache_dir": self.cache_dir,
            "parameters": {
                "max_new_tokens": self.max_new_tokens,
                "temperature": self.temperature,
                "do_sample": self.do_sample
            }
        }
        
        if self.model_loaded and hasattr(self.model, 'get_memory_footprint'):
            try:
                memory_mb = self.model.get_memory_footprint() / 1024 / 1024
                status["memory_usage_mb"] = memory_mb
            except:
                status["memory_usage_mb"] = "unknown"
        
        return status