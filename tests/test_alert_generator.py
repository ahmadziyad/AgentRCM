"""Tests for AlertGenerator functionality."""

from datetime import datetime

from src.compliance_agent.models.document import Document
from src.compliance_agent.services.alert_generator import AlertGenerator, AlertRule, PolicyImpact
from src.compliance_agent.services.alert_storage import AlertStore
from src.compliance_agent.services.alert_notifier import AlertNotifier


def test_alert_rule_matching():
    """Test alert rule keyword matching."""
    rule = AlertRule(
        name="Test Rule",
        keywords=["mandatory", "required"],
        impact_areas=["underwriting"],
        severity="high",
    )
    
    # Test positive match
    assert rule.matches("This is a mandatory requirement")
    assert rule.matches("All underwriters are required to comply")
    
    # Test negative match
    assert not rule.matches("This is optional guidance")
    
    print("✓ Alert rule matching test passed")


def test_alert_rule_excerpt_extraction():
    """Test excerpt extraction from text."""
    rule = AlertRule(
        name="Test Rule",
        keywords=["underwriting", "requirement"],
        impact_areas=["underwriting"],
        severity="high",
    )
    
    text = """
    This is some introductory text.
    New underwriting requirements have been issued.
    All policies must comply with the new requirement.
    This is unrelated text.
    """
    
    excerpts = rule.extract_excerpts(text, max_excerpts=2)
    
    assert len(excerpts) <= 2
    assert any("underwriting" in excerpt.lower() for excerpt in excerpts)
    
    print("✓ Excerpt extraction test passed")


def test_keyword_alert_generation():
    """Test keyword-based alert generation."""
    # Create a document with trigger keywords
    doc = Document(
        id="test_doc_1",
        source="state_bulletin",
        title="California Insurance Bulletin 2024-001",
        content="""
        Effective immediately, all commercial properties must now include 
        additional flood insurance documentation. This is a mandatory requirement
        for all underwriters. New policy forms are required for all transactions.
        """,
        published_date=datetime(2024, 1, 15),
    )
    
    # Create alert generator (without vector store for keyword-only test)
    from unittest.mock import Mock
    mock_vector_store = Mock()
    generator = AlertGenerator(vector_store=mock_vector_store)
    
    # Apply keyword rules
    alerts = generator._apply_keyword_rules(doc)
    
    # Should generate multiple alerts based on different rules
    assert len(alerts) > 0
    
    # Check alert properties
    for alert in alerts:
        assert alert.source_document_id == doc.id
        assert alert.severity in ["high", "medium", "low"]
        assert len(alert.relevant_excerpts) > 0
        assert len(alert.impact_areas) > 0
        assert not alert.acknowledged
    
    print(f"✓ Keyword alert generation test passed ({len(alerts)} alerts generated)")
    
    # Print alert details
    for alert in alerts:
        print(f"  - {alert.title} (Severity: {alert.severity})")
        print(f"    Impact areas: {', '.join(alert.impact_areas)}")


def test_policy_impact_assessment():
    """Test policy impact assessment."""
    doc = Document(
        id="test_doc_2",
        source="alta",
        title="ALTA Update 2024-Q1",
        content="""
        Effective immediately, all title insurance policies must comply with
        new disclosure requirements. This mandatory change affects residential
        and commercial transactions. Underwriters shall review all policies.
        """,
        published_date=datetime(2024, 2, 1),
    )
    
    from unittest.mock import Mock
    mock_vector_store = Mock()
    generator = AlertGenerator(vector_store=mock_vector_store)
    
    # Assess policy impact (synchronous wrapper for async method)
    import asyncio
    impact = asyncio.run(generator.check_policy_impact(doc))
    
    assert isinstance(impact, PolicyImpact)
    assert impact.document_id == doc.id
    assert impact.severity in ["high", "medium", "low"]
    assert len(impact.affected_areas) > 0
    assert len(impact.recommendations) > 0
    
    print(f"✓ Policy impact assessment test passed")
    print(f"  Severity: {impact.severity}")
    print(f"  Affected areas: {', '.join(impact.affected_areas)}")
    print(f"  Recommendations: {len(impact.recommendations)}")


def test_alert_storage():
    """Test alert storage and retrieval."""
    import tempfile
    import os
    
    # Create temporary storage file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        temp_path = f.name
    
    try:
        store = AlertStore(storage_path=temp_path)
        
        # Create test alert
        from src.compliance_agent.models.alert import ComplianceAlert
        alert = ComplianceAlert(
            id="test_alert_1",
            severity="high",
            title="Test Alert",
            description="This is a test alert",
            source_document_id="test_doc_1",
            relevant_excerpts=["Test excerpt"],
            impact_areas=["underwriting"],
        )
        
        # Save alert
        store.save_alert(alert)
        
        # Retrieve alert
        retrieved = store.get_alert_by_id("test_alert_1")
        assert retrieved is not None
        assert retrieved.id == alert.id
        assert retrieved.title == alert.title
        
        # Get recent alerts
        recent = store.get_recent_alerts(limit=10)
        assert len(recent) == 1
        
        # Get by severity
        high_alerts = store.get_alerts_by_severity("high")
        assert len(high_alerts) == 1
        
        # Acknowledge alert
        success = store.acknowledge_alert("test_alert_1")
        assert success
        
        # Verify acknowledgment
        acknowledged = store.get_alert_by_id("test_alert_1")
        assert acknowledged.acknowledged
        
        # Get stats
        stats = store.get_stats()
        assert stats["total_alerts"] == 1
        assert stats["by_severity"]["high"] == 1
        assert stats["acknowledged"] == 1
        
        print("✓ Alert storage test passed")
        
    finally:
        # Clean up
        if os.path.exists(temp_path):
            os.remove(temp_path)


def test_alert_notifier():
    """Test alert notification."""
    from src.compliance_agent.models.alert import ComplianceAlert
    
    notifier = AlertNotifier(notification_channels=["log"], log_level="INFO")
    
    alert = ComplianceAlert(
        id="test_alert_2",
        severity="medium",
        title="Test Notification Alert",
        description="Testing notification system",
        source_document_id="test_doc_2",
        relevant_excerpts=["Important regulatory change"],
        impact_areas=["compliance", "operations"],
    )
    
    # Send single notification
    success = notifier.notify(alert)
    assert success
    
    # Send batch notification
    alerts = [alert]
    results = notifier.notify_batch(alerts)
    assert results["total"] == 1
    assert results["successful"] == 1
    assert results["failed"] == 0
    
    # Format summary
    summary = notifier.format_alert_summary(alerts)
    assert "Test Notification Alert" in summary
    assert "MEDIUM SEVERITY" in summary
    
    print("✓ Alert notifier test passed")


def test_alert_deduplication():
    """Test alert deduplication."""
    from src.compliance_agent.models.alert import ComplianceAlert
    from unittest.mock import Mock
    
    mock_vector_store = Mock()
    generator = AlertGenerator(vector_store=mock_vector_store)
    
    # Create duplicate alerts (same severity and impact areas)
    alerts = [
        ComplianceAlert(
            id="alert_1",
            severity="high",
            title="Alert 1",
            description="Description 1",
            source_document_id="doc_1",
            relevant_excerpts=["Excerpt 1"],
            impact_areas=["underwriting", "compliance"],
        ),
        ComplianceAlert(
            id="alert_2",
            severity="high",
            title="Alert 2",
            description="Description 2",
            source_document_id="doc_1",
            relevant_excerpts=["Excerpt 2"],
            impact_areas=["compliance", "underwriting"],  # Same areas, different order
        ),
        ComplianceAlert(
            id="alert_3",
            severity="medium",
            title="Alert 3",
            description="Description 3",
            source_document_id="doc_1",
            relevant_excerpts=["Excerpt 3"],
            impact_areas=["pricing"],
        ),
    ]
    
    deduplicated = generator._deduplicate_alerts(alerts)
    
    # Should have 2 unique alerts (one high severity, one medium)
    assert len(deduplicated) == 2
    
    # Check that excerpts were merged
    high_alert = next(a for a in deduplicated if a.severity == "high")
    assert len(high_alert.relevant_excerpts) == 2  # Merged from both alerts
    
    print("✓ Alert deduplication test passed")


if __name__ == "__main__":
    print("Running AlertGenerator tests...\n")
    test_alert_rule_matching()
    print()
    test_alert_rule_excerpt_extraction()
    print()
    test_keyword_alert_generation()
    print()
    test_policy_impact_assessment()
    print()
    test_alert_storage()
    print()
    test_alert_notifier()
    print()
    test_alert_deduplication()
    print("\n✅ All alert tests passed!")
