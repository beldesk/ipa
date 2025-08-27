#!/usr/bin/env python3
"""
Email Template Validation Script
Tests all email templates to ensure they render correctly
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from src.core.agents.notification.templates.email_templates import NotificationTemplateEngine
from src.core.agents.notification.templates.template_examples import EmailTemplateExamples


def test_template_rendering():
    """Test all email templates with example data"""
    
    print("🧪 Testing Email Template Rendering...")
    print("=" * 50)
    
    template_engine = NotificationTemplateEngine()
    examples = EmailTemplateExamples.get_all_examples()
    
    results = {
        "passed": 0,
        "failed": 0,
        "errors": []
    }
    
    # Test each template
    template_tests = [
        ("workload_analysis", template_engine.render_workload_analysis, examples["workload_analysis"]),
        ("reallocation_suggestion", template_engine.render_reallocation_suggestion, examples["reallocation_suggestion"]),
        ("urgent_reallocation", template_engine.render_urgent_reallocation, examples["urgent_reallocation"]),
        ("summary_report", template_engine.render_summary_report, examples["summary_report"]),
        ("feedback_confirmation", template_engine.render_feedback_confirmation, examples["feedback_confirmation_accept"]),
        ("system_error", template_engine.render_system_error, examples["system_error"]),
        ("welcome_setup", template_engine.render_welcome_setup, examples["welcome_setup"])
    ]
    
    for template_name, render_method, test_data in template_tests:
        try:
            print(f"Testing {template_name}...", end=" ")
            
            # Render template
            result = render_method(test_data)
            
            # Validate result structure
            assert "html" in result, "Missing HTML content"
            assert "text" in result, "Missing text content"
            assert "subject" in result, "Missing subject"
            assert len(result["html"]) > 100, "HTML content too short"
            assert len(result["text"]) > 50, "Text content too short"
            assert len(result["subject"]) > 5, "Subject too short"
            
            print("✅ PASSED")
            results["passed"] += 1
            
        except Exception as e:
            print(f"❌ FAILED: {str(e)}")
            results["failed"] += 1
            results["errors"].append(f"{template_name}: {str(e)}")
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results:")
    print(f"✅ Passed: {results['passed']}")
    print(f"❌ Failed: {results['failed']}")
    print(f"📈 Success Rate: {(results['passed'] / (results['passed'] + results['failed']) * 100):.1f}%")
    
    if results["errors"]:
        print(f"\n🚨 Errors:")
        for error in results["errors"]:
            print(f"  - {error}")
    
    return results["failed"] == 0


def preview_template(template_name: str = "workload_analysis"):
    """Preview a specific template rendering"""
    
    print(f"🔍 Previewing {template_name} template...")
    print("=" * 50)
    
    template_engine = NotificationTemplateEngine()
    examples = EmailTemplateExamples.get_all_examples()
    
    # Map template names to render methods
    render_methods = {
        "workload_analysis": template_engine.render_workload_analysis,
        "reallocation_suggestion": template_engine.render_reallocation_suggestion,
        "urgent_reallocation": template_engine.render_urgent_reallocation,
        "summary_report": template_engine.render_summary_report,
        "feedback_confirmation": template_engine.render_feedback_confirmation,
        "system_error": template_engine.render_system_error,
        "welcome_setup": template_engine.render_welcome_setup
    }
    
    if template_name not in render_methods:
        print(f"❌ Unknown template: {template_name}")
        print(f"Available templates: {list(render_methods.keys())}")
        return False
    
    try:
        # Get appropriate example data
        if template_name == "feedback_confirmation":
            example_data = examples["feedback_confirmation_accept"]
        else:
            example_data = examples[template_name]
        
        # Render template
        result = render_methods[template_name](example_data)
        
        print(f"📧 Subject: {result['subject']}")
        print(f"📝 HTML Length: {len(result['html'])} characters")
        print(f"📄 Text Length: {len(result['text'])} characters")
        
        # Show first 500 characters of HTML
        print(f"\n🔍 HTML Preview (first 500 chars):")
        print("-" * 50)
        print(result['html'][:500] + "..." if len(result['html']) > 500 else result['html'])
        
        # Show first 300 characters of text
        print(f"\n📝 Text Preview (first 300 chars):")
        print("-" * 50)
        print(result['text'][:300] + "..." if len(result['text']) > 300 else result['text'])
        
        return True
        
    except Exception as e:
        print(f"❌ Error rendering template: {str(e)}")
        return False


def main():
    """Main function"""
    if len(sys.argv) > 1:
        # Preview specific template
        template_name = sys.argv[1]
        success = preview_template(template_name)
        sys.exit(0 if success else 1)
    else:
        # Run all tests
        success = test_template_rendering()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()