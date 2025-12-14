"""Alert generation service for detecting compliance impacts."""

import logging
import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Set

from ..models.alert import ComplianceAlert
from ..models.document import Document
from ..models.rag import SearchResult
from .vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class AlertRule:
    """Defines conditions for generating compliance alerts."""

    def __init__(
        self,
        name: str,
        keywords: List[str],
        impact_areas: List[str],
        severity: str = "medium",
        description_template: str = "",
    ):
        """
        Initialize an alert rule.

        Args:
            name: Name of the alert rule.
            keywords: List of keywords that trigger this rule.
            impact_areas: Business/policy areas impacted by this rule.
            severity: Alert severity level ('high', 'medium', 'low').
            description_template: Template for alert description.
        """
        self.name = name
        self.keywords = [kw.lower() for kw in keywords]
        self.impact_areas = impact_areas
        self.severity = severity
        self.description_template = description_template or (
            f"Regulatory change detected related to {name}"
        )

    def matches(self, text: str) -> bool:
        """
        Check if the rule matches the given text.

        Args:
            text: Text to check against the rule.

        Returns:
            True if any keyword is found in the text.
        """
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.keywords)

    def extract_excerpts(self, text: str, max_excerpts: int = 3) -> List[str]:
        """
        Extract relevant excerpts from text based on keyword matches.

        Args:
            text: Text to extract excerpts from.
            max_excerpts: Maximum number of excerpts to extract.

        Returns:
            List of text excerpts containing keywords.
        """
        excerpts = []
        sentences = self._split_into_sentences(text)

        for sentence in sentences:
            if self.matches(sentence) and len(excerpts) < max_excerpts:
                # Clean and truncate if needed
                excerpt = sentence.strip()
                if len(excerpt) > 300:
                    excerpt = excerpt[:297] + "..."
                excerpts.append(excerpt)

        return excerpts

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.

        Args:
            text: Text to split.

        Returns:
            List of sentences.
        """
        # Simple sentence splitting on period, exclamation, question mark
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]


class PolicyImpact:
    """Represents the impact of a regulatory change on policies."""

    def __init__(
        self,
        document_id: str,
        affected_areas: List[str],
        severity: str,
        description: str,
        recommendations: Optional[List[str]] = None,
    ):
        """
        Initialize a policy impact assessment.

        Args:
            document_id: ID of the document causing the impact.
            affected_areas: List of policy areas affected.
            severity: Impact severity level.
            description: Description of the impact.
            recommendations: Optional list of recommended actions.
        """
        self.document_id = document_id
        self.affected_areas = affected_areas
        self.severity = severity
        self.description = description
        self.recommendations = recommendations or []


class AlertGenerator:
    """Generates compliance alerts from regulatory documents."""

    def __init__(
        self,
        vector_store: VectorStoreManager,
        alert_threshold: float = 0.7,
    ):
        """
        Initialize the alert generator.

        Args:
            vector_store: VectorStoreManager for semantic similarity searches.
            alert_threshold: Minimum similarity score to trigger semantic alerts (0-1).
        """
        self.vector_store = vector_store
        self.alert_threshold = alert_threshold
        self.alert_rules = self._initialize_default_rules()

        logger.info(
            f"AlertGenerator initialized with {len(self.alert_rules)} rules, "
            f"threshold={alert_threshold}"
        )

    def _initialize_default_rules(self) -> List[AlertRule]:
        """
        Initialize default alert rules for common compliance scenarios.

        Returns:
            List of AlertRule objects.
        """
        rules = [
            AlertRule(
                name="Underwriting Requirements Change",
                keywords=[
                    "new requirement",
                    "must now",
                    "shall require",
                    "mandatory",
                    "required to",
                    "underwriting requirement",
                    "underwriter must",
                ],
                impact_areas=["underwriting", "policy_issuance"],
                severity="high",
                description_template="New underwriting requirements have been issued that may affect policy issuance procedures.",
            ),
            AlertRule(
                name="Policy Form Update",
                keywords=[
                    "policy form",
                    "form update",
                    "revised form",
                    "new form",
                    "form requirement",
                    "endorsement",
                ],
                impact_areas=["policy_forms", "documentation"],
                severity="medium",
                description_template="Policy forms or endorsements have been updated and may require review.",
            ),
            AlertRule(
                name="Regulatory Deadline",
                keywords=[
                    "effective immediately",
                    "by date",
                    "deadline",
                    "must comply by",
                    "no later than",
                    "compliance date",
                ],
                impact_areas=["compliance", "operations"],
                severity="high",
                description_template="A regulatory deadline has been announced that requires immediate attention.",
            ),
            AlertRule(
                name="Commercial Property Changes",
                keywords=[
                    "commercial property",
                    "commercial real estate",
                    "commercial transaction",
                    "commercial title",
                ],
                impact_areas=["commercial_underwriting", "risk_assessment"],
                severity="medium",
                description_template="Changes affecting commercial property transactions have been identified.",
            ),
            AlertRule(
                name="Residential Property Changes",
                keywords=[
                    "residential property",
                    "residential real estate",
                    "residential transaction",
                    "home purchase",
                    "residential title",
                ],
                impact_areas=["residential_underwriting", "consumer_protection"],
                severity="medium",
                description_template="Changes affecting residential property transactions have been identified.",
            ),
            AlertRule(
                name="Rate or Premium Changes",
                keywords=[
                    "rate change",
                    "premium",
                    "pricing",
                    "rate filing",
                    "rate approval",
                    "fee schedule",
                ],
                impact_areas=["pricing", "rate_filing"],
                severity="medium",
                description_template="Changes to rates, premiums, or pricing structures have been announced.",
            ),
            AlertRule(
                name="Prohibited Practices",
                keywords=[
                    "prohibited",
                    "shall not",
                    "may not",
                    "forbidden",
                    "restriction",
                    "banned",
                ],
                impact_areas=["compliance", "risk_management"],
                severity="high",
                description_template="New prohibitions or restrictions have been issued that require immediate review.",
            ),
            AlertRule(
                name="Disclosure Requirements",
                keywords=[
                    "disclosure",
                    "must disclose",
                    "inform customer",
                    "notify",
                    "consumer notice",
                ],
                impact_areas=["consumer_protection", "documentation"],
                severity="medium",
                description_template="New disclosure or notification requirements have been established.",
            ),
        ]

        return rules

    async def analyze_new_document(self, document: Document) -> List[ComplianceAlert]:
        """
        Analyze a new document for compliance impacts and generate alerts.

        This method uses both keyword-based rules and semantic similarity
        to detect regulatory changes that may impact operations.

        Args:
            document: The new document to analyze.

        Returns:
            List of ComplianceAlert objects generated from the analysis.
        """
        logger.info(f"Analyzing document for alerts: {document.id}")

        alerts = []

        # Step 1: Apply keyword-based alert rules
        keyword_alerts = self._apply_keyword_rules(document)
        alerts.extend(keyword_alerts)

        # Step 2: Apply semantic similarity detection
        semantic_alerts = await self._apply_semantic_detection(document)
        alerts.extend(semantic_alerts)

        # Step 3: Deduplicate alerts (same document, similar impact areas)
        alerts = self._deduplicate_alerts(alerts)

        logger.info(f"Generated {len(alerts)} alerts for document {document.id}")

        return alerts

    def _apply_keyword_rules(self, document: Document) -> List[ComplianceAlert]:
        """
        Apply keyword-based alert rules to a document.

        Args:
            document: Document to analyze.

        Returns:
            List of alerts generated from keyword matches.
        """
        alerts = []

        for rule in self.alert_rules:
            if rule.matches(document.content):
                # Extract relevant excerpts
                excerpts = rule.extract_excerpts(document.content)

                if excerpts:  # Only create alert if we found relevant excerpts
                    alert = ComplianceAlert(
                        id=f"alert_{uuid.uuid4().hex[:12]}",
                        severity=rule.severity,
                        title=f"{rule.name}: {document.title}",
                        description=rule.description_template,
                        source_document_id=document.id,
                        relevant_excerpts=excerpts,
                        impact_areas=rule.impact_areas,
                        created_at=datetime.utcnow(),
                        acknowledged=False,
                    )
                    alerts.append(alert)

                    logger.debug(
                        f"Keyword rule '{rule.name}' triggered for document {document.id}"
                    )

        return alerts

    async def _apply_semantic_detection(
        self, document: Document
    ) -> List[ComplianceAlert]:
        """
        Apply semantic similarity detection to find related regulatory changes.

        This method searches for similar documents in the vector store to identify
        potential conflicts or updates to existing regulations.

        Args:
            document: Document to analyze.

        Returns:
            List of alerts generated from semantic analysis.
        """
        alerts = []

        # Search for similar documents using key phrases from the new document
        # Extract potential regulatory phrases (sentences with regulatory keywords)
        regulatory_phrases = self._extract_regulatory_phrases(document.content)

        for phrase in regulatory_phrases[:3]:  # Check top 3 phrases
            try:
                # Search for similar content in existing documents
                search_results = await self.vector_store.search(phrase, top_k=3)

                # Filter results to exclude the current document and low scores
                relevant_results = [
                    r
                    for r in search_results
                    if r.document.id != document.id and r.score >= self.alert_threshold
                ]

                if relevant_results:
                    # Generate alert for potential regulatory update/conflict
                    impact_areas = self._infer_impact_areas(phrase)

                    alert = ComplianceAlert(
                        id=f"alert_{uuid.uuid4().hex[:12]}",
                        severity="medium",
                        title=f"Potential Regulatory Update: {document.title}",
                        description=(
                            f"This document may update or conflict with existing regulations. "
                            f"Found {len(relevant_results)} related document(s) in the knowledge base."
                        ),
                        source_document_id=document.id,
                        relevant_excerpts=[phrase[:300]],
                        impact_areas=impact_areas,
                        created_at=datetime.utcnow(),
                        acknowledged=False,
                    )
                    alerts.append(alert)

                    logger.debug(
                        f"Semantic detection found {len(relevant_results)} similar documents "
                        f"for phrase from {document.id}"
                    )

                    break  # Only generate one semantic alert per document

            except Exception as e:
                logger.error(f"Error in semantic detection: {e}")
                continue

        return alerts

    def _extract_regulatory_phrases(self, text: str, max_phrases: int = 5) -> List[str]:
        """
        Extract phrases that likely contain regulatory content.

        Args:
            text: Text to extract phrases from.
            max_phrases: Maximum number of phrases to extract.

        Returns:
            List of regulatory phrases.
        """
        regulatory_keywords = [
            "shall",
            "must",
            "required",
            "prohibited",
            "effective",
            "compliance",
            "regulation",
            "policy",
        ]

        phrases = []
        sentences = re.split(r'[.!?]+', text)

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Skip very short sentences
                continue

            # Check if sentence contains regulatory keywords
            sentence_lower = sentence.lower()
            if any(keyword in sentence_lower for keyword in regulatory_keywords):
                phrases.append(sentence)

            if len(phrases) >= max_phrases:
                break

        return phrases

    def _infer_impact_areas(self, text: str) -> List[str]:
        """
        Infer impact areas from text content.

        Args:
            text: Text to analyze.

        Returns:
            List of inferred impact areas.
        """
        impact_map = {
            "underwriting": ["underwriting", "underwriter", "risk assessment"],
            "policy_issuance": ["policy", "issuance", "issue"],
            "commercial": ["commercial", "business"],
            "residential": ["residential", "home", "consumer"],
            "compliance": ["compliance", "regulation", "regulatory"],
            "documentation": ["document", "form", "record"],
            "pricing": ["rate", "premium", "price", "fee"],
        }

        text_lower = text.lower()
        areas = []

        for area, keywords in impact_map.items():
            if any(keyword in text_lower for keyword in keywords):
                areas.append(area)

        return areas if areas else ["general"]

    def _deduplicate_alerts(self, alerts: List[ComplianceAlert]) -> List[ComplianceAlert]:
        """
        Remove duplicate alerts based on similarity of impact areas and severity.

        Args:
            alerts: List of alerts to deduplicate.

        Returns:
            Deduplicated list of alerts.
        """
        if len(alerts) <= 1:
            return alerts

        unique_alerts = []
        seen_combinations: Set[tuple] = set()

        for alert in alerts:
            # Create a signature based on severity and impact areas
            impact_signature = tuple(sorted(alert.impact_areas))
            signature = (alert.severity, impact_signature)

            if signature not in seen_combinations:
                unique_alerts.append(alert)
                seen_combinations.add(signature)
            else:
                # Merge excerpts into existing alert with same signature
                for existing_alert in unique_alerts:
                    existing_impact = tuple(sorted(existing_alert.impact_areas))
                    if (
                        existing_alert.severity == alert.severity
                        and existing_impact == impact_signature
                    ):
                        # Add unique excerpts
                        for excerpt in alert.relevant_excerpts:
                            if excerpt not in existing_alert.relevant_excerpts:
                                existing_alert.relevant_excerpts.append(excerpt)
                        break

        logger.debug(
            f"Deduplicated {len(alerts)} alerts to {len(unique_alerts)} unique alerts"
        )

        return unique_alerts

    async def check_policy_impact(self, document: Document) -> PolicyImpact:
        """
        Check the impact of a document on existing policies.

        This method analyzes how a new regulatory document might affect
        current policies and procedures.

        Args:
            document: Document to analyze for policy impact.

        Returns:
            PolicyImpact object describing the impact assessment.
        """
        logger.info(f"Checking policy impact for document: {document.id}")

        # Determine affected areas based on document content
        affected_areas = self._infer_impact_areas(document.content)

        # Determine severity based on keyword analysis
        severity = self._assess_impact_severity(document)

        # Generate description
        description = self._generate_impact_description(document, affected_areas)

        # Generate recommendations
        recommendations = self._generate_recommendations(document, affected_areas, severity)

        impact = PolicyImpact(
            document_id=document.id,
            affected_areas=affected_areas,
            severity=severity,
            description=description,
            recommendations=recommendations,
        )

        logger.info(
            f"Policy impact assessment complete: {len(affected_areas)} areas affected, "
            f"severity={severity}"
        )

        return impact

    def _assess_impact_severity(self, document: Document) -> str:
        """
        Assess the severity of a document's impact.

        Args:
            document: Document to assess.

        Returns:
            Severity level: 'high', 'medium', or 'low'.
        """
        content_lower = document.content.lower()

        # High severity indicators
        high_severity_keywords = [
            "effective immediately",
            "must comply",
            "prohibited",
            "mandatory",
            "required",
            "shall",
            "violation",
            "penalty",
        ]

        # Medium severity indicators
        medium_severity_keywords = [
            "should",
            "recommended",
            "guidance",
            "update",
            "change",
            "revised",
        ]

        high_count = sum(
            1 for keyword in high_severity_keywords if keyword in content_lower
        )
        medium_count = sum(
            1 for keyword in medium_severity_keywords if keyword in content_lower
        )

        if high_count >= 3:
            return "high"
        elif high_count >= 1 or medium_count >= 3:
            return "medium"
        else:
            return "low"

    def _generate_impact_description(
        self, document: Document, affected_areas: List[str]
    ) -> str:
        """
        Generate a description of the policy impact.

        Args:
            document: Document causing the impact.
            affected_areas: List of affected policy areas.

        Returns:
            Impact description text.
        """
        areas_text = ", ".join(affected_areas) if affected_areas else "general operations"

        description = (
            f"The document '{document.title}' from {document.source} "
            f"may impact the following areas: {areas_text}. "
            f"Review is recommended to ensure compliance with any new requirements."
        )

        return description

    def _generate_recommendations(
        self, document: Document, affected_areas: List[str], severity: str
    ) -> List[str]:
        """
        Generate recommendations based on policy impact.

        Args:
            document: Document causing the impact.
            affected_areas: List of affected policy areas.
            severity: Impact severity level.

        Returns:
            List of recommended actions.
        """
        recommendations = []

        if severity == "high":
            recommendations.append(
                "Immediate review required: Assign to compliance team within 24 hours"
            )
            recommendations.append(
                "Assess impact on current policies and procedures"
            )
            recommendations.append(
                "Identify any required changes to underwriting guidelines"
            )
        elif severity == "medium":
            recommendations.append(
                "Schedule review with relevant department heads within 1 week"
            )
            recommendations.append(
                "Evaluate need for policy or procedure updates"
            )
        else:
            recommendations.append(
                "Add to next compliance review cycle"
            )
            recommendations.append(
                "Monitor for additional guidance or clarifications"
            )

        # Add area-specific recommendations
        if "underwriting" in affected_areas:
            recommendations.append(
                "Review and update underwriting guidelines if necessary"
            )
        if "policy_forms" in affected_areas or "documentation" in affected_areas:
            recommendations.append(
                "Check if policy forms or documentation need updates"
            )
        if "pricing" in affected_areas:
            recommendations.append(
                "Coordinate with pricing team to assess rate filing requirements"
            )

        return recommendations
