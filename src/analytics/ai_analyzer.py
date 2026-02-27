"""
AI-powered KPI analysis using OpenAI.
Generates insights, summaries, and recommendations from KPI data.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from openai import OpenAI

from ..models import (
    FlowMetrics, 
    OverallMetrics, 
    Alert, 
    AlertSeverity,
    WeeklyReport
)
from ..utils import get_logger, get_env_variable


class AIAnalyzer:
    """
    AI-powered analysis of KPI data using OpenAI.
    Generates executive summaries, insights, and recommendations.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the AI analyzer.
        
        Args:
            config: AI configuration settings
        """
        self.logger = get_logger("ai_analyzer")
        self.config = config or {}
        
        # OpenAI settings
        api_key = get_env_variable("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None
            self.logger.warning("OpenAI API key not configured")
        
        self.model = self.config.get("model", "gpt-4")
        self.max_tokens = self.config.get("max_tokens", 2000)
        self.temperature = self.config.get("temperature", 0.3)
    
    def analyze_kpis(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert]
    ) -> Dict[str, Any]:
        """
        Perform comprehensive AI analysis of KPIs.
        
        Args:
            overall_metrics: Overall chatbot metrics
            flow_metrics: Flow-level metrics
            alerts: Generated alerts
        
        Returns:
            Dictionary with analysis results
        """
        if not self.client:
            return {
                "summary": "AI analysis unavailable (OpenAI not configured)",
                "recommendations": [],
                "insights": []
            }
        
        try:
            # Generate executive summary
            summary = self.generate_executive_summary(
                overall_metrics, flow_metrics, alerts
            )
            
            # Generate recommendations
            recommendations = self.generate_recommendations(
                overall_metrics, flow_metrics, alerts
            )
            
            # Generate flow-specific insights
            insights = self.generate_flow_insights(flow_metrics)
            
            return {
                "summary": summary,
                "recommendations": recommendations,
                "insights": insights
            }
        
        except Exception as e:
            self.logger.error(f"AI analysis failed: {e}")
            return {
                "summary": f"AI analysis error: {str(e)}",
                "recommendations": [],
                "insights": []
            }
    
    def generate_executive_summary(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert]
    ) -> str:
        """
        Generate an executive summary of the weekly KPIs.
        
        Args:
            overall_metrics: Overall metrics
            flow_metrics: Flow-level metrics
            alerts: Generated alerts
        
        Returns:
            Executive summary text
        """
        # Prepare context for the LLM
        context = self._prepare_summary_context(
            overall_metrics, flow_metrics, alerts
        )
        
        prompt = f"""You are a conversational AI analytics expert. Generate a concise executive summary 
(3-4 paragraphs) for leadership based on the following weekly KPI data:

{context}

The summary should:
1. Start with the overall performance assessment
2. Highlight key wins and areas of concern
3. Note any significant week-over-week changes
4. Be professional and data-driven
5. Use specific numbers where relevant

Generate the executive summary:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert in conversational AI metrics and analytics. Provide clear, actionable insights for executives."
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature
        )
        
        return response.choices[0].message.content.strip()
    
    def generate_recommendations(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert]
    ) -> List[str]:
        """
        Generate actionable recommendations based on KPI analysis.
        
        Args:
            overall_metrics: Overall metrics
            flow_metrics: Flow-level metrics
            alerts: Generated alerts
        
        Returns:
            List of recommendation strings
        """
        context = self._prepare_summary_context(
            overall_metrics, flow_metrics, alerts
        )
        
        prompt = f"""Based on the following conversational AI KPI data, provide 3-5 specific, 
actionable recommendations for improving chatbot performance:

{context}

For each recommendation:
1. Be specific about what action to take
2. Reference the specific metric or flow that needs attention
3. Explain the expected impact

Format as a JSON array of strings. Example:
["Recommendation 1", "Recommendation 2", "Recommendation 3"]

Recommendations:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert in conversational AI optimization. Provide actionable recommendations. Always respond with valid JSON."
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=self.temperature
        )
        
        try:
            recommendations = json.loads(response.choices[0].message.content.strip())
            return recommendations if isinstance(recommendations, list) else []
        except json.JSONDecodeError:
            # Parse as plain text if not valid JSON
            text = response.choices[0].message.content.strip()
            return [line.strip("- ").strip() for line in text.split("\n") if line.strip()]
    
    def generate_flow_insights(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> List[Dict[str, Any]]:
        """
        Generate insights for individual flows.
        
        Args:
            flow_metrics: Flow-level metrics
        
        Returns:
            List of flow insight dictionaries
        """
        insights = []
        
        # Focus on flows that need attention
        attention_flows = [
            m for m in flow_metrics
            if self._needs_attention(m)
        ]
        
        if not attention_flows:
            return []
        
        # Prepare flow data
        flow_data = []
        for flow in attention_flows[:5]:  # Limit to top 5
            flow_data.append({
                "name": flow.flow_name,
                "csat": flow.csat_score,
                "csat_change": flow.csat_wow_change,
                "containment": flow.containment_rate,
                "containment_change": flow.containment_wow_change,
                "volume": flow.total_conversations
            })
        
        prompt = f"""Analyze these conversational AI flows that need attention and provide brief insights:

Flows:
{json.dumps(flow_data, indent=2)}

For each flow, provide:
1. A brief assessment (1-2 sentences)
2. The likely root cause of the issue
3. A specific action item

Format as JSON array:
[{{"flow_name": "...", "assessment": "...", "root_cause": "...", "action": "..."}}]

Analysis:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert in conversational AI diagnostics. Provide concise flow-level insights. Always respond with valid JSON."
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=self.temperature
        )
        
        try:
            insights = json.loads(response.choices[0].message.content.strip())
            return insights if isinstance(insights, list) else []
        except json.JSONDecodeError:
            return []
    
    def summarize_for_dashboard(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics]
    ) -> str:
        """
        Generate a brief summary suitable for dashboard display.
        
        Args:
            overall_metrics: Overall metrics
            flow_metrics: Flow-level metrics
        
        Returns:
            Brief summary text (2-3 sentences)
        """
        if not self.client:
            return "AI summary unavailable"
        
        # Quick performance assessment
        csat_status = "stable"
        if overall_metrics.csat_wow_change:
            if overall_metrics.csat_wow_change < -2:
                csat_status = "declining"
            elif overall_metrics.csat_wow_change > 2:
                csat_status = "improving"
        
        prompt = f"""Provide a 2-3 sentence dashboard summary for this conversational AI performance:

- Overall CSAT: {overall_metrics.overall_csat:.2f} (WoW: {overall_metrics.csat_wow_change:+.1f}%)
- Containment: {overall_metrics.overall_containment_rate:.1f}% (WoW: {overall_metrics.containment_wow_change:+.1f}pp)
- Deflection: {overall_metrics.overall_deflection_rate:.1f}% (WoW: {overall_metrics.deflection_wow_change:+.1f}pp)
- Total Conversations: {overall_metrics.total_conversations:,}
- Number of flows: {len(flow_metrics)}
- Top flows: {', '.join(overall_metrics.top_performing_flows[:3])}
- Underperforming: {', '.join(overall_metrics.underperforming_flows[:3])}

Keep it brief and executive-friendly:"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a business analyst. Provide brief, clear summaries."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.3
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            self.logger.error(f"Dashboard summary generation failed: {e}")
            return f"CSAT {csat_status} at {overall_metrics.overall_csat:.2f}"
    
    def _prepare_summary_context(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert]
    ) -> str:
        """Prepare context string for LLM prompts."""
        
        context_parts = [
            "OVERALL METRICS:",
            f"- Week: {overall_metrics.week_start} to {overall_metrics.week_end}",
            f"- Total Conversations: {overall_metrics.total_conversations:,}",
            f"- Overall CSAT: {overall_metrics.overall_csat:.2f}/5 (WoW: {overall_metrics.csat_wow_change:+.2f})" if overall_metrics.overall_csat else "- Overall CSAT: N/A",
            f"- Containment Rate: {overall_metrics.overall_containment_rate:.1f}% (WoW: {overall_metrics.containment_wow_change:+.1f}pp)" if overall_metrics.overall_containment_rate else "- Containment Rate: N/A",
            f"- Deflection Rate: {overall_metrics.overall_deflection_rate:.1f}% (WoW: {overall_metrics.deflection_wow_change:+.1f}pp)" if overall_metrics.overall_deflection_rate else "- Deflection Rate: N/A",
            f"- Escalation Rate: {overall_metrics.overall_escalation_rate:.1f}% (WoW: {overall_metrics.escalation_wow_change:+.1f}pp)" if overall_metrics.overall_escalation_rate else "- Escalation Rate: N/A",
            "",
            f"TOP PERFORMING FLOWS: {', '.join(overall_metrics.top_performing_flows) or 'None identified'}",
            f"UNDERPERFORMING FLOWS: {', '.join(overall_metrics.underperforming_flows) or 'None identified'}",
            "",
            f"ALERTS ({len(alerts)} total):",
        ]
        
        # Add alert details
        critical_alerts = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        warning_alerts = [a for a in alerts if a.severity == AlertSeverity.WARNING]
        
        context_parts.append(f"- Critical: {len(critical_alerts)}")
        context_parts.append(f"- Warning: {len(warning_alerts)}")
        
        for alert in critical_alerts[:3]:  # Top 3 critical
            context_parts.append(f"  * {alert.message}")
        
        # Add flow metrics summary
        context_parts.append("")
        context_parts.append(f"FLOW-LEVEL SUMMARY ({len(flow_metrics)} flows):")
        
        for flow in sorted(flow_metrics, key=lambda x: x.total_conversations, reverse=True)[:10]:
            context_parts.append(
                f"- {flow.flow_name}: Volume={flow.total_conversations}, "
                f"CSAT={flow.csat_score:.2f if flow.csat_score else 'N/A'}, "
                f"Containment={flow.containment_rate:.1f}%" if flow.containment_rate else 'N/A'
            )
        
        return "\n".join(context_parts)
    
    def _needs_attention(self, flow: FlowMetrics) -> bool:
        """Check if a flow needs attention based on metrics."""
        if flow.csat_wow_change and flow.csat_wow_change < -2:
            return True
        if flow.containment_wow_change and flow.containment_wow_change < -5:
            return True
        if flow.csat_score and flow.csat_score < 3.5:
            return True
        if flow.containment_rate and flow.containment_rate < 60:
            return True
        return False
