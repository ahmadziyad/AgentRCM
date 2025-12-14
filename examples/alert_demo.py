"""
Demo script showing the Alert Generator functionality.

This script demonstrates:
1. Creating an AlertGenerator with default rules
2. Analyzing documents for compliance impacts
3. Storing alerts
4. Sending notifications
5. Retrieving and managing alerts
"""

import asyncio
import logging
from datetime import datetime

from src.compliance_agent.models.document import Document
from src.compliance_agent.services import (
    AlertGenerator,
    AlertStore,
    AlertNotifier,
    VectorStoreManager,
    EmbeddingService,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def main():
    """Run the alert generation demo."""
    print("=" * 80)
    print("COMPLIANCE ALERT GENERATOR DEMO")
    print("=" * 80)
    print()
    
    # Initialize services
    print("Initializing services...")
    embedding_service = EmbeddingService()
    vector_store = VectorStoreManager(
        persist_directory="./data/demo_chroma",
        embedding_service=embedding_service
    )
    alert_generator = AlertGenerator(vector_store=vector_store, alert_threshold=0.7)
    alert_store = AlertStore(storage_path="./data/demo_alerts.json")
    alert_notifier = AlertNotifier(notification_channels=["log"], log_level="INFO")
    
    print("✓ Services initialized\n")
    
    # Create sample regulatory documents
    print("Creating sample regulatory documents...")
    
    documents = [
        Document(
            id="state_bulletin_ca_2024_001",
            source="state_bulletin",
            title="California Insurance Bulletin 2024-001: Commercial Property Requirements",
            content="""
            Effective immediately, all commercial properties must now include additional 
            flood insurance documentation as part of the underwriting process. This is a 
            mandatory requirement for all underwriters in the state of California.
            
            New policy forms are required for all commercial transactions. The updated 
            forms must be used no later than March 1, 2024. Failure to comply may result 
            in penalties.
            
            All title insurance companies shall review their current underwriting guidelines 
            and update them to reflect these new requirements. Training for underwriters 
            must be completed by February 15, 2024.
            """,
            published_date=datetime(2024, 1, 15),
            url="https://insurance.ca.gov/bulletins/2024-001",
            metadata={"state": "CA", "category": "commercial_underwriting"}
        ),
        Document(
            id="alta_update_2024_q1",
            source="alta",
            title="ALTA Best Practices Update Q1 2024",
            content="""
            The American Land Title Association announces updated best practices for 
            residential property transactions. New disclosure requirements are now in 
            effect for all residential title insurance policies.
            
            Consumers must be informed of all fees and charges prior to closing. This 
            disclosure must be provided in writing at least 3 business days before the 
            closing date.
            
            Title companies should update their documentation and train staff on the new 
            disclosure procedures. These changes are recommended but not mandatory at 
            this time.
            """,
            published_date=datetime(2024, 2, 1),
            url="https://alta.org/updates/2024-q1",
            metadata={"category": "best_practices"}
        ),
        Document(
            id="underwriting_manual_update_2024",
            source="underwriting_manual",
            title="Internal Underwriting Manual Update - Risk Assessment",
            content="""
            Updated risk assessment procedures for commercial properties. All commercial 
            real estate transactions must now include environmental impact assessments.
            
            Prohibited practices: Underwriters may not approve policies for properties 
            with unresolved environmental liens or pending EPA investigations.
            
            Rate changes: Premium rates for commercial properties in flood zones will 
            increase by 15% effective April 1, 2024. Rate filing has been submitted to 
            all applicable state regulators.
            """,
            published_date=datetime(2024, 2, 15),
            metadata={"section": "5.2", "category": "risk_assessment"}
        ),
    ]
    
    print(f"✓ Created {len(documents)} sample documents\n")
    
    # Analyze each document for compliance impacts
    print("Analyzing documents for compliance impacts...")
    print("-" * 80)
    
    all_alerts = []
    
    for doc in documents:
        print(f"\nAnalyzing: {doc.title}")
        print(f"Source: {doc.source}")
        
        # Generate alerts
        alerts = await alert_generator.analyze_new_document(doc)
        
        print(f"Generated {len(alerts)} alert(s)")
        
        if alerts:
            # Save alerts
            alert_store.save_alerts(alerts)
            all_alerts.extend(alerts)
            
            # Display alert details
            for alert in alerts:
                print(f"  • {alert.title}")
                print(f"    Severity: {alert.severity.upper()}")
                print(f"    Impact Areas: {', '.join(alert.impact_areas)}")
                print(f"    Excerpts: {len(alert.relevant_excerpts)}")
        
        # Check policy impact
        impact = await alert_generator.check_policy_impact(doc)
        print(f"Policy Impact Assessment:")
        print(f"  Severity: {impact.severity}")
        print(f"  Affected Areas: {', '.join(impact.affected_areas)}")
        print(f"  Recommendations: {len(impact.recommendations)}")
    
    print("\n" + "-" * 80)
    print(f"\n✓ Analysis complete. Total alerts generated: {len(all_alerts)}\n")
    
    # Send notifications
    print("Sending alert notifications...")
    notification_results = alert_notifier.notify_batch(all_alerts)
    print(f"✓ Notifications sent: {notification_results['successful']} successful, "
          f"{notification_results['failed']} failed\n")
    
    # Display alert summary
    print("Alert Summary:")
    print("-" * 80)
    summary = alert_notifier.format_alert_summary(all_alerts)
    print(summary)
    print()
    
    # Demonstrate alert retrieval
    print("Alert Retrieval Examples:")
    print("-" * 80)
    
    # Get recent alerts
    recent = alert_store.get_recent_alerts(limit=5)
    print(f"Recent alerts: {len(recent)}")
    
    # Get high severity alerts
    high_severity = alert_store.get_alerts_by_severity("high")
    print(f"High severity alerts: {len(high_severity)}")
    
    # Get unacknowledged alerts
    unacknowledged = alert_store.get_unacknowledged_alerts()
    print(f"Unacknowledged alerts: {len(unacknowledged)}")
    
    # Get statistics
    stats = alert_store.get_stats()
    print(f"\nAlert Statistics:")
    print(f"  Total: {stats['total_alerts']}")
    print(f"  High: {stats['by_severity']['high']}")
    print(f"  Medium: {stats['by_severity']['medium']}")
    print(f"  Low: {stats['by_severity']['low']}")
    print(f"  Acknowledged: {stats['acknowledged']}")
    print(f"  Unacknowledged: {stats['unacknowledged']}")
    
    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\nAlert data saved to: ./data/demo_alerts.json")
    print("You can review the alerts and acknowledge them as needed.")


if __name__ == "__main__":
    asyncio.run(main())
