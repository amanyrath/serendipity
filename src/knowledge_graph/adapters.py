"""
Knowledge Graph Adapters.

Implementations for different knowledge source types:
- StructuredGraphAdapter: For Roam, Logseq, etc.
- VectorizedNotesAdapter: For Notion, Obsidian, Apple Notes
- FiveByFiveAdapter: For users with no existing knowledge base
"""

from typing import Optional
from uuid import UUID

from ..models.knowledge_graph import (
    Expertise,
    FiveByFiveMatrix,
    GraphSummary,
    KnowledgeGap,
    KnowledgeGraph,
    KnowledgeNode,
    NodeType,
    Position,
    Question,
    Topic,
)
from .interface import KnowledgeGraphInterface


class StructuredGraphAdapter(KnowledgeGraphInterface):
    """
    Adapter for structured knowledge graphs (Roam, Logseq).
    Supports direct graph traversal.
    """

    def __init__(self, graph_api_url: str, api_key: Optional[str] = None):
        self.graph_api_url = graph_api_url
        self.api_key = api_key
        self._cache: dict[UUID, KnowledgeGraph] = {}

    async def get_graph(self, user_id: UUID) -> Optional[KnowledgeGraph]:
        """Get the full knowledge graph for a user."""
        if user_id in self._cache:
            return self._cache[user_id]
        # TODO: Implement actual API call to external graph service
        return None

    async def get_summary(self, user_id: UUID) -> Optional[GraphSummary]:
        """Get a high-level summary of the user's knowledge graph."""
        graph = await self.get_graph(user_id)
        if not graph:
            return None

        return GraphSummary(
            user_id=user_id,
            top_topics=[t.name for t in sorted(graph.topics, key=lambda x: -x.depth_score)[:10]],
            spiky_positions=[p.statement for p in sorted(graph.positions, key=lambda x: -x.spikiness)[:3]],
            active_questions=[q.question for q in sorted(graph.questions, key=lambda x: -x.urgency)[:5]],
            expertise_areas=[e.area for e in graph.expertise_areas[:5]],
            notable_gaps=[g.area for g in sorted(graph.gaps, key=lambda x: -x.importance)[:3]],
        )

    async def discover_topics(self, user_id: UUID, limit: int = 10) -> list[Topic]:
        """Discover what topics this user has content about."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return sorted(graph.topics, key=lambda x: -x.depth_score)[:limit]

    async def get_topic_depth(self, user_id: UUID, topic: str) -> float:
        """Get how deeply the user engages with a specific topic."""
        graph = await self.get_graph(user_id)
        if not graph:
            return 0.0
        for t in graph.topics:
            if t.name.lower() == topic.lower():
                return t.depth_score
        return 0.0

    async def semantic_search(
        self, user_id: UUID, query: str, limit: int = 10
    ) -> list[dict]:
        """Find content related to a concept."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []

        # For structured graphs, we search through nodes
        results = []
        query_lower = query.lower()
        for node in graph.nodes:
            if query_lower in node.content.lower():
                results.append({
                    "node_id": str(node.id),
                    "content": node.content,
                    "type": node.node_type.value,
                    "relevance": 0.8,  # Simplified - would use embeddings
                })
        return results[:limit]

    async def get_positions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Position]:
        """Get the user's stated positions."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        if topic:
            return [p for p in graph.positions if topic.lower() in p.domain.lower()]
        return graph.positions

    async def get_spiky_positions(self, user_id: UUID, limit: int = 5) -> list[Position]:
        """Get the user's most contrarian positions."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return sorted(graph.positions, key=lambda x: -x.spikiness)[:limit]

    async def get_questions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Question]:
        """Get open questions the user has."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        if topic:
            return [q for q in graph.questions if topic.lower() in q.domain.lower()]
        return graph.questions

    async def get_active_questions(self, user_id: UUID, limit: int = 5) -> list[Question]:
        """Get the user's most actively pursued questions."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return sorted(graph.questions, key=lambda x: -x.urgency)[:limit]

    async def get_expertise_areas(self, user_id: UUID) -> list[Expertise]:
        """Get areas where the user has expertise to share."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return graph.expertise_areas

    async def get_knowledge_gaps(self, user_id: UUID) -> list[KnowledgeGap]:
        """Get recognized gaps in the user's knowledge."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return graph.gaps

    async def compute_similarity(
        self, user_id: UUID, concept_a: str, concept_b: str
    ) -> float:
        """How related are two concepts in this user's thinking?"""
        graph = await self.get_graph(user_id)
        if not graph:
            return 0.0
        # TODO: Implement using graph structure and embeddings
        return 0.5

    async def compute_user_similarity(
        self, user_a_id: UUID, user_b_id: UUID
    ) -> float:
        """Compute overall similarity between two users' knowledge graphs."""
        summary_a = await self.get_summary(user_a_id)
        summary_b = await self.get_summary(user_b_id)
        if not summary_a or not summary_b:
            return 0.0

        # Simple topic overlap calculation
        topics_a = set(t.lower() for t in summary_a.top_topics)
        topics_b = set(t.lower() for t in summary_b.top_topics)
        if not topics_a or not topics_b:
            return 0.0

        intersection = topics_a & topics_b
        union = topics_a | topics_b
        return len(intersection) / len(union) if union else 0.0

    async def get_related_content(
        self, user_id: UUID, node_id: UUID, depth: int = 1
    ) -> list[dict]:
        """Get content related to a specific node."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []

        # Find connected nodes through edges
        related = []
        visited = {node_id}
        current_layer = [node_id]

        for _ in range(depth):
            next_layer = []
            for current_id in current_layer:
                for edge in graph.edges:
                    target_id = None
                    if edge.source_id == current_id and edge.target_id not in visited:
                        target_id = edge.target_id
                    elif edge.target_id == current_id and edge.source_id not in visited:
                        target_id = edge.source_id

                    if target_id:
                        visited.add(target_id)
                        next_layer.append(target_id)
                        # Find the node
                        for node in graph.nodes:
                            if node.id == target_id:
                                related.append({
                                    "node_id": str(node.id),
                                    "content": node.content,
                                    "type": node.node_type.value,
                                    "depth": _ + 1,
                                })
                                break
            current_layer = next_layer

        return related

    async def is_graph_available(self, user_id: UUID) -> bool:
        """Check if a knowledge graph exists for this user."""
        return user_id in self._cache

    async def get_graph_stats(self, user_id: UUID) -> dict:
        """Get statistics about the user's knowledge graph."""
        graph = await self.get_graph(user_id)
        if not graph:
            return {"available": False}
        return {
            "available": True,
            "node_count": len(graph.nodes),
            "edge_count": len(graph.edges),
            "topic_count": len(graph.topics),
            "position_count": len(graph.positions),
            "question_count": len(graph.questions),
        }


class VectorizedNotesAdapter(KnowledgeGraphInterface):
    """
    Adapter for unstructured notes (Notion, Obsidian, Apple Notes).
    Uses vectorization and semantic search.
    """

    def __init__(self, vector_db_url: str, embedding_model: str = "text-embedding-3-small"):
        self.vector_db_url = vector_db_url
        self.embedding_model = embedding_model
        self._cache: dict[UUID, KnowledgeGraph] = {}

    async def _embed_query(self, query: str) -> list[float]:
        """Generate embedding for a query."""
        # TODO: Implement actual embedding generation
        return [0.0] * 1536  # Placeholder

    async def get_graph(self, user_id: UUID) -> Optional[KnowledgeGraph]:
        """Get the full knowledge graph for a user."""
        if user_id in self._cache:
            return self._cache[user_id]
        # TODO: Construct graph from vectorized content
        return None

    async def get_summary(self, user_id: UUID) -> Optional[GraphSummary]:
        """Get a high-level summary."""
        graph = await self.get_graph(user_id)
        if not graph:
            return None

        return GraphSummary(
            user_id=user_id,
            top_topics=[t.name for t in graph.topics[:10]],
            spiky_positions=[p.statement for p in graph.positions[:3]],
            active_questions=[q.question for q in graph.questions[:5]],
            expertise_areas=[e.area for e in graph.expertise_areas[:5]],
            notable_gaps=[g.area for g in graph.gaps[:3]],
        )

    async def discover_topics(self, user_id: UUID, limit: int = 10) -> list[Topic]:
        """Discover topics through clustering of vectorized content."""
        # TODO: Implement topic discovery via clustering
        return []

    async def get_topic_depth(self, user_id: UUID, topic: str) -> float:
        """Get topic depth based on content volume and recency."""
        # TODO: Implement based on vector search results
        return 0.5

    async def semantic_search(
        self, user_id: UUID, query: str, limit: int = 10
    ) -> list[dict]:
        """Find content using vector similarity search."""
        embedding = await self._embed_query(query)
        # TODO: Query vector database
        return []

    async def get_positions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Position]:
        """Extract positions from vectorized content."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        if topic:
            return [p for p in graph.positions if topic.lower() in p.domain.lower()]
        return graph.positions

    async def get_spiky_positions(self, user_id: UUID, limit: int = 5) -> list[Position]:
        """Get spiky positions."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return sorted(graph.positions, key=lambda x: -x.spikiness)[:limit]

    async def get_questions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Question]:
        """Extract questions from vectorized content."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        if topic:
            return [q for q in graph.questions if topic.lower() in q.domain.lower()]
        return graph.questions

    async def get_active_questions(self, user_id: UUID, limit: int = 5) -> list[Question]:
        """Get active questions."""
        graph = await self.get_graph(user_id)
        if not graph:
            return []
        return sorted(graph.questions, key=lambda x: -x.urgency)[:limit]

    async def get_expertise_areas(self, user_id: UUID) -> list[Expertise]:
        """Infer expertise from content depth."""
        graph = await self.get_graph(user_id)
        return graph.expertise_areas if graph else []

    async def get_knowledge_gaps(self, user_id: UUID) -> list[KnowledgeGap]:
        """Infer gaps from question patterns."""
        graph = await self.get_graph(user_id)
        return graph.gaps if graph else []

    async def compute_similarity(
        self, user_id: UUID, concept_a: str, concept_b: str
    ) -> float:
        """Compute similarity using embeddings."""
        # TODO: Implement using vector similarity
        return 0.5

    async def compute_user_similarity(
        self, user_a_id: UUID, user_b_id: UUID
    ) -> float:
        """Compute similarity between users' vectorized content."""
        summary_a = await self.get_summary(user_a_id)
        summary_b = await self.get_summary(user_b_id)
        if not summary_a or not summary_b:
            return 0.0

        topics_a = set(t.lower() for t in summary_a.top_topics)
        topics_b = set(t.lower() for t in summary_b.top_topics)
        if not topics_a or not topics_b:
            return 0.0

        intersection = topics_a & topics_b
        union = topics_a | topics_b
        return len(intersection) / len(union) if union else 0.0

    async def get_related_content(
        self, user_id: UUID, node_id: UUID, depth: int = 1
    ) -> list[dict]:
        """Get related content via vector similarity."""
        # TODO: Implement using vector search
        return []

    async def is_graph_available(self, user_id: UUID) -> bool:
        """Check if vectorized content exists."""
        return user_id in self._cache

    async def get_graph_stats(self, user_id: UUID) -> dict:
        """Get statistics."""
        graph = await self.get_graph(user_id)
        if not graph:
            return {"available": False}
        return {
            "available": True,
            "node_count": len(graph.nodes),
            "topic_count": len(graph.topics),
        }


class FiveByFiveAdapter(KnowledgeGraphInterface):
    """
    Adapter for the 5x5 matrix fallback.
    For users with no existing knowledge base who complete
    the 15-minute onboarding flow.
    """

    def __init__(self):
        self._matrices: dict[UUID, FiveByFiveMatrix] = {}

    def set_matrix(self, matrix: FiveByFiveMatrix) -> None:
        """Store a user's 5x5 matrix."""
        self._matrices[matrix.user_id] = matrix

    async def get_graph(self, user_id: UUID) -> Optional[KnowledgeGraph]:
        """Convert 5x5 matrix to a knowledge graph."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return None

        nodes = []

        # Convert questions to nodes
        for q in matrix.active_questions:
            nodes.append(KnowledgeNode(
                user_id=user_id,
                node_type=NodeType.QUESTION,
                content=q.question,
                metadata={"domain": q.domain, "urgency": q.urgency},
            ))

        # Convert positions to nodes
        for p in matrix.spiky_positions:
            nodes.append(KnowledgeNode(
                user_id=user_id,
                node_type=NodeType.POSITION,
                content=p.statement,
                metadata={"domain": p.domain, "spikiness": p.spikiness},
            ))

        # Convert insights to nodes
        for insight in matrix.recent_insights:
            nodes.append(KnowledgeNode(
                user_id=user_id,
                node_type=NodeType.INSIGHT,
                content=insight,
            ))

        # Convert expertise to nodes
        for e in matrix.expertise_claims:
            nodes.append(KnowledgeNode(
                user_id=user_id,
                node_type=NodeType.EXPERTISE,
                content=f"{e.area}: {e.description}",
                metadata={"depth": e.depth},
            ))

        # Convert gaps to nodes
        for g in matrix.knowledge_gaps:
            nodes.append(KnowledgeNode(
                user_id=user_id,
                node_type=NodeType.GAP,
                content=f"{g.area}: {g.description}",
                metadata={"importance": g.importance},
            ))

        return KnowledgeGraph(
            user_id=user_id,
            nodes=nodes,
            edges=[],  # 5x5 matrix doesn't have explicit edges
            topics=[],  # Derived from content
            positions=matrix.spiky_positions,
            questions=matrix.active_questions,
            expertise_areas=matrix.expertise_claims,
            gaps=matrix.knowledge_gaps,
            node_count=len(nodes),
        )

    async def get_summary(self, user_id: UUID) -> Optional[GraphSummary]:
        """Get summary directly from 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return None

        # Extract unique domains as topics
        domains = set()
        for q in matrix.active_questions:
            domains.add(q.domain)
        for p in matrix.spiky_positions:
            domains.add(p.domain)

        return GraphSummary(
            user_id=user_id,
            top_topics=list(domains)[:10],
            spiky_positions=[p.statement for p in matrix.spiky_positions[:3]],
            active_questions=[q.question for q in matrix.active_questions[:5]],
            expertise_areas=[e.area for e in matrix.expertise_claims[:5]],
            notable_gaps=[g.area for g in matrix.knowledge_gaps[:3]],
        )

    async def discover_topics(self, user_id: UUID, limit: int = 10) -> list[Topic]:
        """Discover topics from 5x5 matrix domains."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []

        domains = {}
        for q in matrix.active_questions:
            domains[q.domain] = domains.get(q.domain, 0) + 1
        for p in matrix.spiky_positions:
            domains[p.domain] = domains.get(p.domain, 0) + 1

        return [
            Topic(name=domain, depth_score=min(count / 5, 1.0))
            for domain, count in sorted(domains.items(), key=lambda x: -x[1])[:limit]
        ]

    async def get_topic_depth(self, user_id: UUID, topic: str) -> float:
        """Get topic depth based on matrix entries."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return 0.0

        count = 0
        topic_lower = topic.lower()
        for q in matrix.active_questions:
            if topic_lower in q.domain.lower():
                count += 1
        for p in matrix.spiky_positions:
            if topic_lower in p.domain.lower():
                count += 1
        for e in matrix.expertise_claims:
            if topic_lower in e.area.lower():
                count += 2  # Expertise weighted higher

        return min(count / 5, 1.0)

    async def semantic_search(
        self, user_id: UUID, query: str, limit: int = 10
    ) -> list[dict]:
        """Simple text search over 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []

        results = []
        query_lower = query.lower()

        for q in matrix.active_questions:
            if query_lower in q.question.lower():
                results.append({
                    "type": "question",
                    "content": q.question,
                    "relevance": 0.8,
                })

        for p in matrix.spiky_positions:
            if query_lower in p.statement.lower():
                results.append({
                    "type": "position",
                    "content": p.statement,
                    "relevance": 0.8,
                })

        for insight in matrix.recent_insights:
            if query_lower in insight.lower():
                results.append({
                    "type": "insight",
                    "content": insight,
                    "relevance": 0.7,
                })

        return results[:limit]

    async def get_positions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Position]:
        """Get positions from 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []
        if topic:
            return [p for p in matrix.spiky_positions if topic.lower() in p.domain.lower()]
        return matrix.spiky_positions

    async def get_spiky_positions(self, user_id: UUID, limit: int = 5) -> list[Position]:
        """Get spiky positions sorted by spikiness."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []
        return sorted(matrix.spiky_positions, key=lambda x: -x.spikiness)[:limit]

    async def get_questions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Question]:
        """Get questions from 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []
        if topic:
            return [q for q in matrix.active_questions if topic.lower() in q.domain.lower()]
        return matrix.active_questions

    async def get_active_questions(self, user_id: UUID, limit: int = 5) -> list[Question]:
        """Get active questions sorted by urgency."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return []
        return sorted(matrix.active_questions, key=lambda x: -x.urgency)[:limit]

    async def get_expertise_areas(self, user_id: UUID) -> list[Expertise]:
        """Get expertise claims from 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        return matrix.expertise_claims if matrix else []

    async def get_knowledge_gaps(self, user_id: UUID) -> list[KnowledgeGap]:
        """Get knowledge gaps from 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        return matrix.knowledge_gaps if matrix else []

    async def compute_similarity(
        self, user_id: UUID, concept_a: str, concept_b: str
    ) -> float:
        """Compute similarity based on co-occurrence in matrix."""
        # Simple implementation - concepts are similar if they
        # appear in the same matrix entries
        return 0.5

    async def compute_user_similarity(
        self, user_a_id: UUID, user_b_id: UUID
    ) -> float:
        """Compute similarity between two users' matrices."""
        summary_a = await self.get_summary(user_a_id)
        summary_b = await self.get_summary(user_b_id)
        if not summary_a or not summary_b:
            return 0.0

        # Topic overlap
        topics_a = set(t.lower() for t in summary_a.top_topics)
        topics_b = set(t.lower() for t in summary_b.top_topics)

        if not topics_a and not topics_b:
            return 0.0
        if not topics_a or not topics_b:
            return 0.0

        intersection = topics_a & topics_b
        union = topics_a | topics_b
        return len(intersection) / len(union) if union else 0.0

    async def get_related_content(
        self, user_id: UUID, node_id: UUID, depth: int = 1
    ) -> list[dict]:
        """5x5 matrix doesn't have explicit relationships."""
        return []

    async def is_graph_available(self, user_id: UUID) -> bool:
        """Check if matrix exists for user."""
        return user_id in self._matrices

    async def get_graph_stats(self, user_id: UUID) -> dict:
        """Get statistics about the 5x5 matrix."""
        matrix = self._matrices.get(user_id)
        if not matrix:
            return {"available": False}
        return {
            "available": True,
            "questions_count": len(matrix.active_questions),
            "positions_count": len(matrix.spiky_positions),
            "insights_count": len(matrix.recent_insights),
            "expertise_count": len(matrix.expertise_claims),
            "gaps_count": len(matrix.knowledge_gaps),
            "total_items": (
                len(matrix.active_questions) +
                len(matrix.spiky_positions) +
                len(matrix.recent_insights) +
                len(matrix.expertise_claims) +
                len(matrix.knowledge_gaps)
            ),
        }
